"""File des taches longues (analyse, generation).

Une seule tache a la fois, dans un fil a part : Ollama traite une
requete a la fois et la sandbox est couteuse. Les taches et leurs
evenements sont en base : une tache en cours lors d'un arret devient
`interrupted` au demarrage suivant, une tache en attente est reprise.

Chaque runner tient un verrou de fichier tant qu'il vit (`Presence`).
Une tache `running` dont le runner ne tient plus son verrou est
orpheline ; celle d'un runner vivant n'est jamais interrompue, et
aucun runner ne commence une tache tant qu'une autre est en cours,
meme si plusieurs processus partagent la base.
"""

import errno
import json
import logging
import re
import secrets
import threading
import time
import weakref
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None
    import msvcrt

from backend.errors import ErreurAPI
from database.connection import connect


FILE_MAX = 20
PAR_UTILISATEUR = 3
MESSAGE_MAX = 500

# Pauses entre deux essais d'ecriture en base (verrou passager).
PAUSES = (0.2, 1.0, 3.0)

MESSAGE_INTERRUPTION = (
    "Tâche interrompue par un arrêt du serveur : relancez-la."
)
MESSAGE_PERDUE = (
    "Tâche interrompue : son résultat n'a pas pu être enregistré. "
    "Relancez-la."
)
MESSAGE_INTERNE = (
    "Erreur interne pendant la tâche. Le détail est dans le journal "
    "du serveur."
)

journal = logging.getLogger("eduforge.taches")


class Annulation(Exception):
    """La tache s'arrete a la demande de l'utilisateur."""


class EchecTache(Exception):
    """Echec explique a l'utilisateur."""

    def __init__(self, code, message):

        super().__init__(message)
        self.code = code
        self.message = message


class Occupe(Exception):
    """Le verrou est tenu par un autre."""


VERROU_TENU = {
    errno.EACCES, errno.EAGAIN, errno.EWOULDBLOCK,
    getattr(errno, "EDEADLK", errno.EAGAIN)
}

IDENTIFIANT_RUNNER = re.compile(r"[A-Za-z0-9-]{1,40}")


def dossier_presence(db_path):
    """Dossier des verrous de presence des runners d'une base."""

    chemin = Path(db_path)

    return chemin.with_name(chemin.name + ".taches")


def verrouiller(fichier):
    """Verrou exclusif non bloquant ; Occupe s'il est deja tenu."""

    fichier.seek(0)

    try:
        if fcntl is not None:
            fcntl.flock(fichier.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        else:
            msvcrt.locking(fichier.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError as erreur:
        if erreur.errno in VERROU_TENU:
            raise Occupe() from erreur
        raise


class Presence:
    """Verrou de fichier tenu tant que le runner vit.

    Le systeme le libere a la mort du processus. Si le systeme de
    fichiers ne permet pas de verrou, la presence est inactive et tout
    autre runner est tenu pour mort (comportement d'un seul processus).
    """

    def __init__(self, db_path, runner_id):

        self.dossier = dossier_presence(db_path)
        self.actif = False

        try:
            self.dossier.mkdir(exist_ok=True)
            fichier = open(self.dossier / f"{runner_id}.lock", "a+")
        except OSError:
            journal.warning("Presence des runners indisponible", exc_info=True)
            return

        weakref.finalize(self, fichier.close)

        try:
            verrouiller(fichier)
        except (Occupe, OSError):
            journal.warning("Verrou de presence impossible", exc_info=True)
            return

        self.actif = True

    def vivant(self, runner_id):

        if not self.actif or not runner_id:
            return False

        if not IDENTIFIANT_RUNNER.fullmatch(runner_id):
            return False

        chemin = self.dossier / f"{runner_id}.lock"

        try:
            fichier = open(chemin, "r+")
        except FileNotFoundError:
            return False
        except OSError:
            journal.warning("Presence de %s illisible", runner_id)
            return False

        with fichier:
            try:
                verrouiller(fichier)
            except Occupe:
                return True
            except OSError:
                journal.warning("Presence de %s illisible", runner_id)
                return False

        # Verrou obtenu : son proprietaire est mort.
        try:
            chemin.unlink()
        except OSError:
            pass

        return False


def ajouter_evenement(connexion, job_id, etape, message, horodatage):

    connexion.execute(
        "INSERT INTO job_events (job_id, seq, at, step, message) "
        "SELECT ?, COALESCE(MAX(seq), 0) + 1, ?, ?, ? "
        "FROM job_events WHERE job_id = ?",
        (
            job_id, horodatage, etape[:40], str(message)[:MESSAGE_MAX],
            job_id
        )
    )


def vue(ligne, evenements=None):

    resultat = {
        "job_id": ligne["job_id"],
        "type": ligne["kind"],
        "statut": ligne["status"],
        "parametres": json.loads(ligne["params_json"]),
        "cree_le": ligne["created_at"],
        "commence_le": ligne["started_at"],
        "termine_le": ligne["finished_at"],
        "resultat": (
            json.loads(ligne["result_json"])
            if ligne["result_json"] else None
        ),
        "erreur": (
            {"code": ligne["error_code"], "message": ligne["error_message"]}
            if ligne["error_code"] else None
        ),
        "annulation_demandee": bool(ligne["cancel_requested"])
    }

    if evenements is not None:
        resultat["evenements"] = [
            {
                "seq": evenement["seq"],
                "etape": evenement["step"],
                "message": evenement["message"],
                "horodatage": evenement["at"]
            }
            for evenement in evenements
        ]

    return resultat


class Tache:
    """Ce qu'un executeur voit de sa tache."""

    def __init__(self, runner, ligne):

        self.runner = runner
        self.job_id = ligne["job_id"]
        self.kind = ligne["kind"]
        self.user_id = ligne["user_id"]
        self.params = json.loads(ligne["params_json"])
        self.terminee = False

    def evenement(self, etape, message):

        self.runner.evenement(self.job_id, etape, message)

    def annulee(self):

        return self.runner.annulation_demandee(self.job_id)

    def verifier(self):
        """Point d'arret : leve Annulation si elle a ete demandee."""

        if self.annulee():
            raise Annulation()

    def terminer(self, connexion, resultat):
        """Marque la tache reussie, dans la transaction de l'appelant.

        Si l'annulation a ete demandee entre-temps, leve Annulation :
        la transaction de l'appelant est alors annulee avec elle.
        """

        maintenant = self.runner.horloge()

        curseur = connexion.execute(
            "UPDATE jobs SET status = 'succeeded', result_json = ?, "
            "finished_at = ? WHERE job_id = ? AND status = 'running' "
            "AND cancel_requested = 0",
            (
                json.dumps(resultat, ensure_ascii=False), maintenant,
                self.job_id
            )
        )

        if curseur.rowcount != 1:
            raise Annulation()

        ajouter_evenement(
            connexion, self.job_id, "fin", "Tâche terminée.", maintenant
        )
        self.terminee = True


class JobRunner:

    def __init__(
        self, db_path, executeurs, *, file_max=FILE_MAX,
        par_utilisateur=PAR_UTILISATEUR, horloge=time.time
    ):

        self.db_path = db_path
        self.executeurs = executeurs
        self.file_max = file_max
        self.par_utilisateur = par_utilisateur
        self.horloge = horloge
        self.verrou = threading.Lock()
        self.fil = None
        self.en_cours = None
        self.runner_id = "RUN-" + secrets.token_hex(8)
        self.presence = Presence(db_path, self.runner_id)

        self.reprendre()

    # --- Cycle de vie ---

    def reprendre(self):
        """Au demarrage : taches orphelines closes, file reprise."""

        with connect(self.db_path) as connexion:

            connexion.execute("BEGIN IMMEDIATE")
            self.nettoyer(connexion, self.horloge())

            en_attente = connexion.execute(
                "SELECT 1 FROM jobs WHERE status = 'queued' LIMIT 1"
            ).fetchone()

        if en_attente:
            with self.verrou:
                self.demarrer()

    def nettoyer(self, connexion, maintenant):
        """Clot les taches `running` qu'aucun runner vivant n'execute.

        Dans la transaction de l'appelant. Retourne True si une tache
        est reellement en cours, ici ou dans un autre processus.
        """

        vivante = False

        for ligne in connexion.execute(
            "SELECT job_id, runner_id FROM jobs WHERE status = 'running'"
        ).fetchall():

            if ligne["runner_id"] == self.runner_id:
                if ligne["job_id"] == self.en_cours:
                    vivante = True
                    continue
                # Fin non enregistree par ce runner.
                message = MESSAGE_PERDUE

            elif self.presence.vivant(ligne["runner_id"]):
                vivante = True
                continue

            else:
                message = MESSAGE_INTERRUPTION

            connexion.execute(
                "UPDATE jobs SET status = 'interrupted', "
                "finished_at = ?, error_code = 'tache_interrompue', "
                "error_message = ? WHERE job_id = ?",
                (maintenant, message, ligne["job_id"])
            )
            ajouter_evenement(
                connexion, ligne["job_id"], "interruption", message,
                maintenant
            )

        return vivante

    def demarrer(self):
        """Lance le fil de traitement s'il ne tourne pas (sous verrou)."""

        if self.fil is None or not self.fil.is_alive():
            self.fil = threading.Thread(
                target=self.boucle, name="eduforge-taches", daemon=True
            )
            self.fil.start()

    def attendre(self, delai=None):
        """Attend la fin du traitement de la file (tests, arret)."""

        fil = self.fil
        if fil is not None:
            fil.join(delai)

    def boucle(self):

        erreurs = 0

        while True:

            try:
                # Prendre la tache suivante et, s'il n'y en a plus,
                # arreter le fil se font sous le verrou de submit.
                with self.verrou:
                    ligne = self.prendre()
                    if ligne is None:
                        self.fil = None
                        return

            except Exception:
                # Base verrouillee ou indisponible : nouvel essai, puis
                # abandon ; le prochain submit relance le fil.
                self.en_cours = None
                journal.exception("File des taches illisible")

                if erreurs >= len(PAUSES):
                    with self.verrou:
                        self.fil = None
                    return

                time.sleep(PAUSES[erreurs])
                erreurs += 1
                continue

            erreurs = 0

            try:
                self.executer(ligne)
            finally:
                self.en_cours = None

    def prendre(self):

        maintenant = self.horloge()

        with connect(self.db_path) as connexion:

            connexion.execute("BEGIN IMMEDIATE")

            # Une tache vivante, d'ici ou d'un autre processus : celui
            # qui l'execute prendra la suivante.
            if self.nettoyer(connexion, maintenant):
                return None

            ligne = connexion.execute(
                "SELECT * FROM jobs WHERE status = 'queued' "
                "ORDER BY created_at, rowid LIMIT 1"
            ).fetchone()

            if ligne is None:
                return None

            connexion.execute(
                "UPDATE jobs SET status = 'running', started_at = ?, "
                "runner_id = ? WHERE job_id = ?",
                (maintenant, self.runner_id, ligne["job_id"])
            )
            ajouter_evenement(
                connexion, ligne["job_id"], "debut", "Tâche commencée.",
                maintenant
            )
            # Avant la validation : aucun nettoyage ne la voit orpheline.
            self.en_cours = ligne["job_id"]

        return dict(ligne)

    def executer(self, ligne):

        tache = Tache(self, ligne)
        executeur = self.executeurs.get(ligne["kind"])

        try:

            if executeur is None:
                raise EchecTache("type_inconnu", "Type de tâche inconnu.")

            resultat = executeur(tache)

            if not tache.terminee:
                with connect(self.db_path) as connexion:
                    connexion.execute("BEGIN IMMEDIATE")
                    tache.terminer(connexion, resultat or {})

        except Annulation:
            self.finir(tache.job_id, "cancelled", None, None, "Tâche annulée.")

        except EchecTache as echec:
            self.finir(
                tache.job_id, "failed", echec.code, echec.message,
                echec.message
            )

        except Exception:
            journal.exception("Tache %s en echec", tache.job_id)
            self.finir(
                tache.job_id, "failed", "erreur_interne", MESSAGE_INTERNE,
                MESSAGE_INTERNE
            )

    def finir(self, job_id, statut, code, message, evenement):
        """Enregistre la fin, avec quelques essais. Si elle reste
        impossible, la tache devient orpheline et le nettoyage suivant
        la clot (`interrupted`)."""

        for essai in range(len(PAUSES) + 1):

            try:
                self.ecrire_fin(job_id, statut, code, message, evenement)
                return

            except Exception:
                if essai == len(PAUSES):
                    journal.exception(
                        "Fin de la tache %s non enregistree", job_id
                    )
                    return

                journal.warning(
                    "Fin de la tache %s : nouvel essai", job_id,
                    exc_info=True
                )
                time.sleep(PAUSES[essai])

    def ecrire_fin(self, job_id, statut, code, message, evenement):

        maintenant = self.horloge()

        with connect(self.db_path) as connexion:

            connexion.execute("BEGIN IMMEDIATE")

            curseur = connexion.execute(
                "UPDATE jobs SET status = ?, error_code = ?, "
                "error_message = ?, finished_at = ? "
                "WHERE job_id = ? AND status = 'running'",
                (statut, code, message, maintenant, job_id)
            )

            if curseur.rowcount == 1:
                ajouter_evenement(
                    connexion, job_id, statut, evenement, maintenant
                )

    # --- Operations ---

    def submit(self, kind, params, user):
        """Met une tache en file ; retourne son identifiant."""

        if kind not in self.executeurs:
            raise ValueError(f"Type de tache inconnu : {kind}")

        job_id = "JOB-" + secrets.token_hex(8)
        maintenant = self.horloge()

        with self.verrou:

            with connect(self.db_path) as connexion:

                connexion.execute("BEGIN IMMEDIATE")
                self.nettoyer(connexion, maintenant)

                actives = connexion.execute(
                    "SELECT COUNT(*) FROM jobs "
                    "WHERE status IN ('queued', 'running')"
                ).fetchone()[0]

                if actives >= self.file_max:
                    raise ErreurAPI(
                        429, "file_pleine",
                        f"La file est pleine ({self.file_max} tâches). "
                        "Réessayez plus tard."
                    )

                du_compte = connexion.execute(
                    "SELECT COUNT(*) FROM jobs WHERE user_id = ? "
                    "AND status IN ('queued', 'running')",
                    (user.user_id,)
                ).fetchone()[0]

                if du_compte >= self.par_utilisateur:
                    raise ErreurAPI(
                        429, "trop_de_taches",
                        f"Vous avez déjà {self.par_utilisateur} tâches "
                        "en attente ou en cours."
                    )

                connexion.execute(
                    "INSERT INTO jobs (job_id, kind, user_id, params_json, "
                    "status, created_at) VALUES (?, ?, ?, ?, 'queued', ?)",
                    (
                        job_id, kind, user.user_id,
                        json.dumps(params, ensure_ascii=False), maintenant
                    )
                )
                ajouter_evenement(
                    connexion, job_id, "file", "Tâche en attente.",
                    maintenant
                )

            self.demarrer()

        return job_id

    def annuler(self, job_id):
        """En attente : annulee tout de suite. En cours : a l'etape
        suivante. Terminee : 409."""

        maintenant = self.horloge()

        with connect(self.db_path) as connexion:

            connexion.execute("BEGIN IMMEDIATE")
            self.nettoyer(connexion, maintenant)

            ligne = connexion.execute(
                "SELECT status FROM jobs WHERE job_id = ?", (job_id,)
            ).fetchone()

            if ligne is None:
                raise introuvable()

            if ligne["status"] == "queued":
                connexion.execute(
                    "UPDATE jobs SET status = 'cancelled', "
                    "cancel_requested = 1, finished_at = ? "
                    "WHERE job_id = ?",
                    (maintenant, job_id)
                )
                ajouter_evenement(
                    connexion, job_id, "cancelled",
                    "Tâche annulée avant son début.", maintenant
                )

            elif ligne["status"] == "running":
                connexion.execute(
                    "UPDATE jobs SET cancel_requested = 1 "
                    "WHERE job_id = ?",
                    (job_id,)
                )
                ajouter_evenement(
                    connexion, job_id, "annulation",
                    "Annulation demandée : arrêt à la fin de l'étape "
                    "en cours.", maintenant
                )

            else:
                raise ErreurAPI(
                    409, "tache_terminee", "Cette tâche est déjà terminée."
                )

    def evenement(self, job_id, etape, message):

        with connect(self.db_path) as connexion:
            connexion.execute("BEGIN IMMEDIATE")
            ajouter_evenement(
                connexion, job_id, etape, message, self.horloge()
            )

    def annulation_demandee(self, job_id):

        with connect(self.db_path) as connexion:
            ligne = connexion.execute(
                "SELECT cancel_requested FROM jobs WHERE job_id = ?",
                (job_id,)
            ).fetchone()

        return bool(ligne and ligne["cancel_requested"])

    # --- Lecture ---

    def ligne(self, job_id):

        with connect(self.db_path) as connexion:
            return connexion.execute(
                "SELECT * FROM jobs WHERE job_id = ?", (job_id,)
            ).fetchone()

    def detail(self, job_id, apres=0):

        with connect(self.db_path) as connexion:

            ligne = connexion.execute(
                "SELECT * FROM jobs WHERE job_id = ?", (job_id,)
            ).fetchone()

            if ligne is None:
                raise introuvable()

            evenements = connexion.execute(
                "SELECT * FROM job_events WHERE job_id = ? AND seq > ? "
                "ORDER BY seq",
                (job_id, apres)
            ).fetchall()

        return vue(ligne, evenements)

    def lister(self, user_id, limite=50):

        with connect(self.db_path) as connexion:
            lignes = connexion.execute(
                "SELECT * FROM jobs WHERE user_id = ? "
                "ORDER BY created_at DESC, rowid DESC LIMIT ?",
                (user_id, limite)
            ).fetchall()

        return [vue(ligne) for ligne in lignes]


def introuvable():

    return ErreurAPI(404, "tache_introuvable", "Tâche introuvable.")
