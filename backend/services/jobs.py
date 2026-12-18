"""File des taches longues (analyse, generation).

Une seule tache a la fois, dans un fil a part : Ollama traite une
requete a la fois et la sandbox est couteuse. Les taches et leurs
evenements sont en base : une tache en cours lors d'un arret devient
`interrupted` au demarrage suivant, une tache en attente est reprise.
"""

import json
import logging
import secrets
import threading
import time

from backend.errors import ErreurAPI
from database.connection import connect


FILE_MAX = 20
PAR_UTILISATEUR = 3
MESSAGE_MAX = 500

MESSAGE_INTERRUPTION = (
    "Tâche interrompue par un arrêt du serveur : relancez-la."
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

        self.reprendre()

    # --- Cycle de vie ---

    def reprendre(self):
        """Au demarrage : une tache restee en cours a ete interrompue."""

        maintenant = self.horloge()

        with connect(self.db_path) as connexion:

            connexion.execute("BEGIN IMMEDIATE")

            en_cours = [
                ligne["job_id"] for ligne in connexion.execute(
                    "SELECT job_id FROM jobs WHERE status = 'running'"
                )
            ]

            for job_id in en_cours:
                connexion.execute(
                    "UPDATE jobs SET status = 'interrupted', "
                    "finished_at = ?, error_code = 'tache_interrompue', "
                    "error_message = ? WHERE job_id = ?",
                    (maintenant, MESSAGE_INTERRUPTION, job_id)
                )
                ajouter_evenement(
                    connexion, job_id, "interruption",
                    MESSAGE_INTERRUPTION, maintenant
                )

            en_attente = connexion.execute(
                "SELECT 1 FROM jobs WHERE status = 'queued' LIMIT 1"
            ).fetchone()

        if en_attente:
            with self.verrou:
                self.demarrer()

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

        while True:

            # Prendre la tache suivante et, s'il n'y en a plus,
            # arreter le fil se font sous le verrou de submit.
            with self.verrou:
                ligne = self.prendre()
                if ligne is None:
                    self.fil = None
                    return

            self.executer(ligne)

    def prendre(self):

        maintenant = self.horloge()

        with connect(self.db_path) as connexion:

            connexion.execute("BEGIN IMMEDIATE")

            ligne = connexion.execute(
                "SELECT * FROM jobs WHERE status = 'queued' "
                "ORDER BY created_at, rowid LIMIT 1"
            ).fetchone()

            if ligne is None:
                return None

            connexion.execute(
                "UPDATE jobs SET status = 'running', started_at = ? "
                "WHERE job_id = ?",
                (maintenant, ligne["job_id"])
            )
            ajouter_evenement(
                connexion, ligne["job_id"], "debut", "Tâche commencée.",
                maintenant
            )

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

        maintenant = self.horloge()

        try:
            with connect(self.db_path) as connexion:
                connexion.execute("BEGIN IMMEDIATE")
                connexion.execute(
                    "UPDATE jobs SET status = ?, error_code = ?, "
                    "error_message = ?, finished_at = ? "
                    "WHERE job_id = ? AND status = 'running'",
                    (statut, code, message, maintenant, job_id)
                )
                ajouter_evenement(
                    connexion, job_id, statut, evenement, maintenant
                )
        except Exception:
            journal.exception("Fin de la tache %s non enregistree", job_id)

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
