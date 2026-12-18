"""Verification, regle d'approbation et vues de la banque.

S'appuie sans les modifier sur QuestionBank, BankManagement,
verify_content, estimate_content_difficulty et check_content.
"""

import json
import sqlite3

from pydantic import ValidationError

from agents.generation_schemas import (
    GeneratedExercise,
    GeneratedQCM,
    GeneratedSummary
)
from backend.errors import ErreurAPI
from database.connection import connect
from database.management import BankManagement
from tools.content_checks import check_content
from tools.difficulty_estimator import estimate_content_difficulty
from tools.scientific_verifier import verify_content


PERMIS = {"verified", "not_applicable"}
FORCABLES = {"not_verifiable", "requires_human_review"}
BLOQUANTS = {"incorrect", "ambiguous"}
GRAVITES_BLOQUANTES = {"majeure", "critique"}
COMMENTAIRE_FORCE_MIN = 20

# Cles d'un enonce montrables a un etudiant (liste blanche).
ENONCE = (
    "question", "option_a", "option_b", "option_c", "option_d",
    "statement", "title", "definition", "key_points", "example",
    "common_mistakes", "takeaway"
)

MODELES = {
    "qcm": GeneratedQCM,
    "theorique": GeneratedExercise,
    "pratique": GeneratedExercise,
    "fiche_revision": GeneratedSummary
}

MESSAGES_TRANSITION = {
    "Transition de statut interdite.":
        "Ce changement de statut n'est pas permis.",
    "Le contenu original doit etre approuve.":
        "Approuvez d'abord le contenu original.",
    "Reexaminer d'abord les variantes approuvees.":
        "Réexaminez d'abord les variantes approuvées de ce contenu."
}

MESSAGES_MODIFICATION = {
    "Modification interdite pour ce statut.":
        "Seul un contenu en attente ou à réviser peut être modifié.",
    "Contenu possedant des variantes.":
        "Ce contenu a des variantes : il ne peut plus être modifié.",
    "Modification du type interdite.":
        "Le type d'un contenu ne peut pas changer."
}


def introuvable():

    return ErreurAPI(404, "contenu_introuvable", "Contenu introuvable.")


def charger(bank, content_id):

    ligne = bank.get_content(content_id)

    if ligne is None:
        raise introuvable()

    return ligne


def item_de(ligne):
    """Objet Pydantic du contenu, tel que les agents l'ont produit."""

    payload = {
        cle: valeur for cle, valeur in ligne["payload"].items()
        if cle != "status"
    }

    return MODELES[ligne["content_type"]].model_validate(payload)


def contenu_expose(ligne):
    """Contenu sans son statut : seul le statut SQL fait foi."""

    return {
        cle: valeur for cle, valeur in ligne["payload"].items()
        if cle != "status"
    }


# --- Rapports ---

def vers_rapport(ligne, empreinte):

    details = json.loads(ligne["payload_json"])

    return {
        "report_id": ligne["report_id"],
        "methode": ligne["method"],
        "statut": ligne["status"],
        "explication": details.get("explanation", ""),
        "verifie_le": ligne["created_at"],
        "a_jour": details.get("empreinte_contenu") == empreinte,
        "details": details
    }


def verify_and_store(content_id, bank):
    """Verifie le contenu et enregistre les deux rapports."""

    ligne = charger(bank, content_id)
    item = item_de(ligne)

    rapport = verify_content(item)
    details = rapport.model_dump(mode="json")
    details["empreinte_contenu"] = ligne["fingerprint"]

    difficulte = None
    if not isinstance(item, GeneratedSummary):
        difficulte = estimate_content_difficulty(item)

    with connect(bank.db_path) as connexion:

        curseur = connexion.execute(
            "INSERT INTO verification_reports "
            "(content_id, method, status, payload_json) "
            "VALUES (?, ?, ?, ?)",
            (
                content_id, rapport.method, rapport.status,
                json.dumps(details, ensure_ascii=False)
            )
        )
        report_id = curseur.lastrowid

        if difficulte is not None:
            connexion.execute(
                "INSERT INTO difficulty_reports "
                "(content_id, score, estimated_difficulty, aligned, "
                "payload_json) VALUES (?, ?, ?, ?, ?)",
                (
                    content_id, difficulte.score,
                    difficulte.estimated_difficulty,
                    int(difficulte.aligned),
                    json.dumps(difficulte.to_dict(), ensure_ascii=False)
                )
            )

        enregistre = connexion.execute(
            "SELECT * FROM verification_reports WHERE report_id = ?",
            (report_id,)
        ).fetchone()

    return vers_rapport(enregistre, ligne["fingerprint"])


def dernier_rapport(bank, content_id, empreinte):

    with connect(bank.db_path) as connexion:
        ligne = connexion.execute(
            "SELECT * FROM verification_reports WHERE content_id = ? "
            "ORDER BY report_id DESC LIMIT 1",
            (content_id,)
        ).fetchone()

    return vers_rapport(ligne, empreinte) if ligne else None


def latest_fresh_report(content_id, bank):
    """Dernier rapport, s'il porte sur la version actuelle du contenu."""

    ligne = charger(bank, content_id)
    rapport = dernier_rapport(bank, content_id, ligne["fingerprint"])

    return rapport if rapport and rapport["a_jour"] else None


def rapport_difficulte(bank, content_id):

    with connect(bank.db_path) as connexion:
        ligne = connexion.execute(
            "SELECT * FROM difficulty_reports WHERE content_id = ? "
            "ORDER BY report_id DESC LIMIT 1",
            (content_id,)
        ).fetchone()

    if ligne is None:
        return None

    return {
        "score": ligne["score"],
        "difficulte_estimee": ligne["estimated_difficulty"],
        "alignee": bool(ligne["aligned"]),
        "recommandation": json.loads(
            ligne["payload_json"]
        ).get("recommendation")
    }


def anomalies_bloquantes(item):

    return [
        {
            "critere": anomalie.criterion,
            "gravite": anomalie.severity,
            "description": anomalie.description,
            "suggestion": anomalie.suggestion
        }
        for anomalie in check_content(item)
        if anomalie.severity in GRAVITES_BLOQUANTES
    ]


# --- Approbation ---

def controler_approbation(ligne, commentaire, force, bank):
    """Applique la regle d'approbation ; retourne vrai si forcee."""

    item = item_de(ligne)

    if anomalies_bloquantes(item):
        raise ErreurAPI(
            409, "anomalie_bloquante",
            "Approbation impossible : le contrôle du contenu signale "
            "une anomalie majeure ou critique à corriger."
        )

    rapport = latest_fresh_report(ligne["content_id"], bank)

    if rapport is None:
        raise ErreurAPI(
            409, "verification_requise",
            "Aucun rapport à jour : lancer la vérification "
            "avant d'approuver."
        )

    if rapport["statut"] in BLOQUANTS:
        raise ErreurAPI(
            409, "verification_echouee",
            "Approbation impossible : la vérification a conclu "
            f"« {rapport['statut']} »."
        )

    if rapport["statut"] in FORCABLES:

        if not force or len(commentaire) < COMMENTAIRE_FORCE_MIN:
            raise ErreurAPI(
                409, "validation_forcee_requise",
                "La vérification automatique n'a pas pu conclure. "
                "Pour approuver quand même, cochez « forcer » et "
                f"justifiez en {COMMENTAIRE_FORCE_MIN} caractères "
                "au moins."
            )

        return True

    return False


def review_content(
    identifier, target, new_status, comment, user, force=False,
    *, bank, store
):
    """Change le statut ; le validateur est l'utilisateur connecte."""

    forcee = False

    if target == "content":

        ligne = charger(bank, identifier)

        if new_status == "approved":
            forcee = controler_approbation(ligne, comment, force, bank)

    try:
        resultat = BankManagement(bank).review(
            identifier, new_status, user.username, comment, target
        )
    except KeyError:
        raise introuvable() from None
    except ValueError as erreur:
        raise ErreurAPI(
            409, "transition_interdite",
            MESSAGES_TRANSITION.get(
                str(erreur), "Ce changement de statut n'est pas permis."
            )
        ) from None

    if forcee:
        store.audit(user.user_id, "approbation_forcee", identifier, {
            "commentaire": comment
        })

    return resultat


# --- Modification ---

def modifier(content_id, donnees, bank):

    ligne = charger(bank, content_id)

    try:
        item = MODELES[ligne["content_type"]].model_validate(donnees)
    except ValidationError as erreur:
        champs = sorted({
            ".".join(str(p) for p in detail["loc"])[:60]
            for detail in erreur.errors()
        })[:5]
        raise ErreurAPI(
            422, "contenu_invalide",
            "Contenu invalide. Champs concernés : "
            + ", ".join(champs) + "."
        ) from None

    try:
        bank.update_content(content_id, item)
    except KeyError:
        raise introuvable() from None
    except sqlite3.IntegrityError:
        raise ErreurAPI(
            409, "doublon",
            "Contenu identique à "
            f"{existant(bank, item) or 'un contenu existant'}."
        ) from None
    except ValueError as erreur:
        if str(erreur) == "Identifiant incompatible.":
            raise ErreurAPI(
                422, "identifiant_incompatible",
                "L'identifiant du contenu ne peut pas changer."
            ) from None
        raise ErreurAPI(
            409, "modification_interdite",
            MESSAGES_MODIFICATION.get(
                str(erreur), "Modification impossible."
            )
        ) from None


def existant(bank, item):

    from database.repository import prepare_content

    empreinte = prepare_content(item)["fingerprint"]

    with connect(bank.db_path) as connexion:
        ligne = connexion.execute(
            "SELECT content_id FROM contents WHERE fingerprint = ?",
            (empreinte,)
        ).fetchone()

    return ligne["content_id"] if ligne else None


# --- Vues ---

def historique(bank, identifier, target):

    return BankManagement(bank).history(identifier, target)


def resume(ligne, bank):

    rapport = dernier_rapport(bank, ligne["content_id"], ligne["fingerprint"])

    return {
        "content_id": ligne["content_id"],
        "type": ligne["content_type"],
        "concept": ligne["concept"],
        "bloom": ligne["bloom_level"],
        "difficulte": ligne["difficulty"],
        "statut": ligne["status"],
        "document_id": ligne["document_id"],
        "cree_le": ligne["created_at"],
        "verification": (
            rapport["statut"] if rapport and rapport["a_jour"] else None
        )
    }


def detail(content_id, bank):

    ligne = charger(bank, content_id)
    rapport = dernier_rapport(bank, content_id, ligne["fingerprint"])

    return {
        **resume(ligne, bank),
        "contenu": contenu_expose(ligne),
        "rapport": rapport if rapport and rapport["a_jour"] else None,
        "rapport_difficulte": rapport_difficulte(bank, content_id),
        "anomalies_bloquantes": anomalies_bloquantes(item_de(ligne)),
        "historique": historique(bank, content_id, "content")
    }


def enonce(payload):

    contenu = payload.get("content", payload)
    if isinstance(contenu, dict) and "content" in contenu:
        contenu = contenu["content"]

    return {cle: contenu[cle] for cle in ENONCE if cle in contenu}


def student_view(identifiant, type_, payload):
    """Vue etudiant : enonce seul, par liste blanche de cles."""

    concept = payload.get("concept") or (
        payload.get("content", {}).get("concept")
        if isinstance(payload.get("content"), dict) else None
    )

    return {
        "identifiant": identifiant,
        "type": type_,
        "concept": concept,
        "content": enonce(payload)
    }


def variante_resume(ligne):

    equivalence = None
    if ligne["variant_type"] == "semantic":
        equivalence = bool(
            ligne["payload"].get("semantic_equivalence_verified")
        )

    return {
        "variant_id": ligne["variant_id"],
        "variant_type": ligne["variant_type"],
        "original_id": ligne["original_id"],
        "template_id": ligne["template_id"],
        "statut": ligne["status"],
        "cree_le": ligne["created_at"],
        "equivalence_demontree": equivalence
    }


def charger_variante(bank, variant_id):

    with connect(bank.db_path) as connexion:
        ligne = connexion.execute(
            "SELECT * FROM variants WHERE variant_id = ?", (variant_id,)
        ).fetchone()

    if ligne is None:
        raise ErreurAPI(
            404, "variante_introuvable", "Variante introuvable."
        )

    resultat = dict(ligne)
    resultat["payload"] = json.loads(resultat.pop("payload_json"))

    return resultat

