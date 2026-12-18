"""Sessions de passation : correction, enregistrement, indicateurs."""

import hashlib
import hmac
import json
import random
import secrets
import time

from backend.errors import ErreurAPI
from database.connection import connect
from evaluation.psychometrics import (
    diagnostic,
    difficulty_index,
    discrimination_index,
    niveau_observe,
    point_biserial_corrected,
    spearman,
)
from evaluation.responses import FichierRefuse, ResponseImport, parse_responses_csv
from evaluation.synthetic import simuler_rasch
from exports.model import from_content, from_variant

LETTRES = "ABCD"
MAX_REJETS = 200


def nombre(texte):
    try:
        return float(texte.strip().replace(",", "."))
    except ValueError:
        return None


class Correcteur:
    """Clé de chaque item ; une permutation est ramenée à son original."""

    def __init__(self, connexion):
        self.connexion = connexion
        self.cache = {}

    def cle(self, identifiant):
        if identifiant not in self.cache:
            self.cache[identifiant] = self._charger(identifiant)
        return self.cache[identifiant]

    def _charger(self, identifiant):
        ligne = self.connexion.execute(
            "SELECT * FROM contents WHERE content_id = ?", (identifiant,)).fetchone()
        if ligne is not None:
            return from_content(dict(ligne)), identifiant
        ligne = self.connexion.execute(
            "SELECT * FROM variants WHERE variant_id = ?", (identifiant,)).fetchone()
        if ligne is None:
            return None
        # La lettre choisie est jugée sur la clé de la variante : le résultat
        # est le même qu'après retour à la lettre de l'original.
        item = from_variant(dict(ligne))
        if ligne["variant_type"] == "option_shuffle":
            return item, ligne["original_id"]
        return item, identifiant

    def corriger(self, identifiant, reponse):
        """(item de rattachement, juste ou None, raison du rejet ou None)."""
        trouve = self.cle(identifiant)
        if trouve is None:
            return None, None, "item inconnu"
        item, rattachement = trouve
        if item.type == "qcm":
            if reponse is None:
                return rattachement, None, None
            if reponse.upper() not in LETTRES or len(reponse) != 1:
                return None, None, "réponse hors A à D"
            return rattachement, int(reponse.upper() == item.bonne_reponse), None
        if item.reponse_numerique is None:
            return None, None, "question ouverte, non corrigeable automatiquement"
        if reponse is None:
            return rattachement, None, None
        valeur = nombre(reponse)
        juste = valeur is not None and abs(valeur - item.reponse_numerique) <= 1e-9
        return rattachement, int(juste), None


def importer(db_path, user, titre, data, synthetique=False):
    try:
        fichier = parse_responses_csv(data)
    except FichierRefuse as erreur:
        raise ErreurAPI(422, "fichier_refuse", str(erreur)) from None
    return enregistrer(db_path, user, titre, fichier, synthetique)


def enregistrer(db_path, user, titre, fichier: ResponseImport, synthetique):
    sel = secrets.token_bytes(32)
    session_id = "PAS-" + secrets.token_hex(8)
    rejets = list(fichier.rejets)
    corrigees = {}

    with connect(db_path) as connexion:
        correcteur = Correcteur(connexion)
        for numero, (participant, identifiant, reponse) in zip(fichier.numeros, fichier.lignes):
            item, juste, raison = correcteur.corriger(identifiant, reponse)
            pseudonyme = hmac.new(sel, participant.encode(), hashlib.sha256).hexdigest()[:16]
            if raison is None and (pseudonyme, item) in corrigees:
                raison = "doublon après regroupement des permutations"
            if raison is not None:
                rejets.append({"ligne": numero, "raison": raison})
            else:
                corrigees[(pseudonyme, item)] = juste
        if not any(v is not None for v in corrigees.values()):
            raisons = sorted({r["raison"] for r in rejets})
            raise ErreurAPI(422, "aucune_reponse",
                            "Aucune réponse exploitable" + (" : " + ", ".join(raisons) if raisons else "") + ".")
        rejets.sort(key=lambda r: r["ligne"])
        connexion.execute(
            "INSERT INTO sessions_passation VALUES (?, ?, ?, ?, ?, ?)",
            (session_id, titre, user.user_id, time.time(), int(synthetique), json.dumps({
                "rejets": rejets[:MAX_REJETS], "nombre_rejets": len(rejets),
                "avertissements": fichier.avertissements}, ensure_ascii=False)))
        connexion.executemany(
            "INSERT INTO reponses VALUES (?, ?, ?, ?)",
            [(session_id, p, i, juste) for (p, i), juste in corrigees.items()])
    return analyser(db_path, session_id)


def demonstration(db_path, user, participants, graine):
    """Session simulée sur les questions de la banque corrigeables seules."""
    with connect(db_path) as connexion:
        correcteur = Correcteur(connexion)
        items = {}
        for (identifiant,) in connexion.execute(
                "SELECT content_id FROM contents ORDER BY content_id").fetchall() + \
                connexion.execute("SELECT variant_id FROM variants WHERE variant_type = 'numeric' "
                                  "ORDER BY variant_id").fetchall():
            item = correcteur.cle(identifiant)[0]
            if item.type == "qcm" and item.bonne_reponse or item.reponse_numerique is not None:
                items[identifiant] = item
    if not items:
        raise ErreurAPI(409, "banque_vide", "Aucune question corrigeable automatiquement dans la banque.")

    alea = random.Random(graine)
    lignes = []
    for participant, identifiant, juste in simuler_rasch(
            {i: alea.gauss(0, 1) for i in items}, participants, graine):
        item = items[identifiant]
        if item.type == "qcm":
            reponse = item.bonne_reponse if juste else alea.choice(
                [x for x in LETTRES if x != item.bonne_reponse])
        else:
            reponse = item.reponse_attendue if juste else str(item.reponse_numerique + 1)
        lignes.append((participant, identifiant, reponse))
    fichier = ResponseImport(lignes=lignes, numeros=list(range(2, len(lignes) + 2)))
    return enregistrer(db_path, user, f"Démonstration (graine {graine})", fichier, True)


def lister(db_path):
    with connect(db_path) as connexion:
        return [{**dict(ligne), "synthetique": bool(ligne["synthetique"])}
                for ligne in connexion.execute(
                    "SELECT s.session_id, s.titre, s.cree_le, s.synthetique, "
                    "COUNT(DISTINCT r.participant) AS participants, COUNT(DISTINCT r.item) AS items "
                    "FROM sessions_passation s JOIN reponses r USING (session_id) "
                    "GROUP BY s.session_id ORDER BY s.cree_le DESC LIMIT 200")]


def analyser(db_path, session_id):
    with connect(db_path) as connexion:
        session = connexion.execute(
            "SELECT * FROM sessions_passation WHERE session_id = ?", (session_id,)).fetchone()
        if session is None:
            raise ErreurAPI(404, "session_introuvable", "Session de passation introuvable.")
        lignes = connexion.execute(
            "SELECT participant, item, correct FROM reponses WHERE session_id = ?",
            (session_id,)).fetchall()
        estimes = dict(connexion.execute(
            "SELECT content_id, score FROM difficulty_reports d WHERE report_id = "
            "(SELECT MAX(report_id) FROM difficulty_reports WHERE content_id = d.content_id)"
        ).fetchall())
        notions = dict(connexion.execute("SELECT content_id, concept FROM contents").fetchall())

    participants = sorted({ligne["participant"] for ligne in lignes})
    reponses = {(ligne["participant"], ligne["item"]): ligne["correct"] for ligne in lignes}
    identifiants = sorted({ligne["item"] for ligne in lignes})
    totaux = [sum(reponses.get((p, i)) or 0 for i in identifiants) for p in participants]

    items = []
    for identifiant in identifiants:
        vecteur = [reponses.get((p, identifiant)) for p in participants]
        p, d = difficulty_index(vecteur), discrimination_index(vecteur, totaux)
        items.append({
            "item": identifiant, "notion": notions.get(identifiant),
            "reponses": sum(r is not None for r in vecteur), "p": p, "d": d,
            "point_biserial": point_biserial_corrected(vecteur, totaux),
            "niveau_observe": niveau_observe(p), "diagnostic": diagnostic(d),
            "score_estime": estimes.get(identifiant),
        })

    importe = json.loads(session["import_json"])
    avertissements = list(importe["avertissements"])
    if len(participants) < 30:
        avertissements.append("Moins de 30 participants : indicateurs instables, à lire avec prudence.")
    if len(participants) < 10:
        avertissements.append("Moins de 10 participants : discrimination non calculée.")
    couples = [(i["score_estime"], 1 - i["p"]) for i in items
               if i["score_estime"] is not None and i["p"] is not None]
    return {
        "session_id": session_id, "titre": session["titre"], "cree_le": session["cree_le"],
        "synthetique": bool(session["synthetique"]), "participants": len(participants),
        "items": items,
        "distribution": [{"score": s, "effectif": totaux.count(s)} for s in range(len(identifiants) + 1)],
        "comparaison": {"effectif": len(couples),
                        "spearman": spearman([a for a, _ in couples], [b for _, b in couples])},
        "rejets": importe["rejets"], "nombre_rejets": importe["nombre_rejets"],
        "avertissements": avertissements,
    }
