"""Variantes et assistant pedagogique (lot 13.6).

- Permutations d'un QCM et variantes numeriques : immediates.
- Reformulations : par la file de taches (Ollama).
- Un original defectueux ne produit pas de variante : rapport a jour
  `incorrect` ou `ambiguous`, ou anomalie bloquante de check_content.
  Un original en attente est accepte ; ses variantes restent des
  brouillons a valider.
"""

import functools
import logging
import threading

from agents.generation_schemas import GeneratedQCM, GeneratedSummary
from backend.errors import ErreurAPI
from backend.routers.health import modeles_installes
from backend.services import bank as banque
from backend.services.jobs import EchecTache
from database.connection import connect
from database.importer import import_variant
from database.repository import QuestionBank
from optimization.service import PedagogicalQAService
from tools.numeric_variants import TEMPLATES, generate_numeric_variants
from tools.qcm_variants import generate_qcm_variants
from tools.semantic_variants import SemanticVariantService


# Calculs isoles et questions a Ollama : bornes, sans file d'attente.
CALCULS = threading.BoundedSemaphore(2)
QUESTIONS = threading.BoundedSemaphore(1)

journal = logging.getLogger("eduforge.variantes")


# --- Original ---

def controler_original(ligne, bank):
    """Refuse un original defectueux (409)."""

    if ligne["status"] == "rejected":
        raise ErreurAPI(
            409, "original_rejete",
            "Un contenu rejeté ne produit pas de variante."
        )

    rapport = banque.latest_fresh_report(ligne["content_id"], bank)

    if rapport is not None and rapport["statut"] in banque.BLOQUANTS:
        raise ErreurAPI(
            409, "original_defectueux",
            "La vérification de l'original a conclu "
            f"« {rapport['statut']} » : corrigez-le avant d'en faire "
            "des variantes."
        )

    if banque.anomalies_bloquantes(banque.item_de(ligne)):
        raise ErreurAPI(
            409, "original_defectueux",
            "Le contrôle de l'original signale une anomalie majeure ou "
            "critique : corrigez-le avant d'en faire des variantes."
        )


def inserer(connexion, lignes):
    """Insere les variantes nouvelles ; (creees, existantes)."""

    creees = existantes = 0
    vues = set()

    for ligne in lignes:

        if ligne["variant_id"] in vues or connexion.execute(
            "SELECT 1 FROM variants WHERE variant_id = ?",
            (ligne["variant_id"],)
        ).fetchone():
            existantes += 1
            continue

        vues.add(ligne["variant_id"])
        import_variant(connexion, ligne)
        creees += 1

    return creees, existantes


def inserer_variantes(db_path, lignes):

    with connect(db_path) as connexion:
        connexion.execute("BEGIN IMMEDIATE")
        return inserer(connexion, lignes)


def resultat(bank, lignes, creees, existantes):

    identifiants = list(dict.fromkeys(ligne["variant_id"] for ligne in lignes))

    return {
        "creees": creees,
        "existantes": existantes,
        "variantes": [
            banque.variante_resume(banque.charger_variante(bank, identifiant))
            for identifiant in identifiants
        ]
    }


# --- Permutations ---

def creer_permutations(content_id, nombre, graine, bank):

    # Meme verrou que la modification : l'original ne change pas
    # pendant que ses permutations sont construites.
    with banque.Verrous(content_id):

        ligne = banque.charger(bank, content_id)
        controler_original(ligne, bank)
        item = banque.item_de(ligne)

        if not isinstance(item, GeneratedQCM):
            raise ErreurAPI(
                422, "permutation_impossible",
                "Seul un QCM peut être permuté."
            )

        try:
            variantes = generate_qcm_variants(
                item, count=nombre, seed=graine
            )
        except (TypeError, ValueError) as erreur:
            raise ErreurAPI(
                422, "permutation_impossible",
                f"Permutation impossible : {erreur}"
            ) from None

        lignes = [variante.to_dict() for variante in variantes]
        creees, existantes = inserer_variantes(bank.db_path, lignes)

    return resultat(bank, lignes, creees, existantes)


# --- Reformulations ---

def demander_reformulations(content_id, nombre, user, bank, runner):

    ligne = banque.charger(bank, content_id)
    controler_original(ligne, bank)

    if isinstance(banque.item_de(ligne), GeneratedSummary):
        raise ErreurAPI(
            422, "reformulation_impossible",
            "Une fiche de révision ne se reformule pas."
        )

    return runner.submit(
        "reformulation", {"content_id": content_id, "nombre": nombre}, user
    )


def echec_ollama(erreur):

    if modeles_installes() is None:
        return EchecTache(
            "ollama_injoignable",
            "Ollama injoignable : lancez le service Ollama, puis "
            "relancez la tâche."
        )

    return EchecTache(
        "reformulation_echouee",
        f"Échec de la reformulation : {str(erreur)[:300]}"
    )


def executer_reformulation(tache, *, db_path):

    bank = QuestionBank(db_path)
    content_id = tache.params["content_id"]
    nombre = tache.params["nombre"]

    ligne = bank.get_content(content_id)
    if ligne is None:
        raise EchecTache("contenu_introuvable", "Contenu introuvable.")

    # L'original a pu changer depuis la demande.
    try:
        controler_original(ligne, bank)
    except ErreurAPI as erreur:
        raise EchecTache(erreur.code, erreur.message) from None

    empreinte = ligne["fingerprint"]
    item = banque.item_de(ligne)
    service = SemanticVariantService()
    lignes = []
    rejetees = 0

    for numero in range(1, nombre + 1):

        tache.verifier()

        try:
            variante = service.generate(item)
        except (TypeError, ValueError) as erreur:
            # Reformulation ecartee par les controles (nombres, code).
            rejetees += 1
            tache.evenement(
                "reformulation",
                f"Reformulation {numero}/{nombre} écartée : {erreur}"
            )
            continue
        except Exception as erreur:
            raise echec_ollama(erreur) from None

        lignes.append(variante.to_dict())
        tache.evenement(
            "reformulation", f"Reformulation {numero}/{nombre} retenue."
        )

    tache.verifier()

    if not lignes:
        raise EchecTache(
            "aucune_reformulation_valide",
            "Aucune reformulation n'a passé les contrôles (nombres, "
            "code, longueur). Relancez la demande."
        )

    # Les appels a Ollama durent : l'original est recontrole, sous le
    # verrou de la modification et de la validation, avant l'insertion.
    with banque.Verrous(content_id), connect(db_path) as connexion:

        actuelle = bank.get_content(content_id)

        if actuelle is None or actuelle["fingerprint"] != empreinte:
            raise EchecTache(
                "original_modifie",
                "L'original a été modifié pendant la reformulation : "
                "relancez la demande."
            )

        try:
            controler_original(actuelle, bank)
        except ErreurAPI as erreur:
            raise EchecTache(erreur.code, erreur.message) from None

        connexion.execute("BEGIN IMMEDIATE")
        creees, existantes = inserer(connexion, lignes)

        sortie = {
            "content_id": content_id,
            "variantes": list(dict.fromkeys(
                ligne["variant_id"] for ligne in lignes
            )),
            "creees": creees,
            "existantes": existantes,
            "rejetees": rejetees,
            "equivalence_demontree": False
        }
        tache.terminer(connexion, sortie)

    return sortie


# --- Variantes numeriques ---

def modeles():

    return [
        {
            "template_id": modele.template_id,
            "domaine": modele.domain,
            "concept": modele.concept,
            "enonce": modele.statement
        }
        for modele in TEMPLATES.values()
    ]


def creer_numeriques(template_id, nombre, graine, bank):

    if template_id not in TEMPLATES:
        raise ErreurAPI(
            404, "modele_inconnu", "Modèle paramétrique inconnu."
        )

    if not CALCULS.acquire(blocking=False):
        raise ErreurAPI(
            503, "serveur_occupe",
            "Deux calculs sont déjà en cours. Réessayez dans un instant."
        )

    try:
        variantes = generate_numeric_variants(
            template_id, count=nombre, seed=graine
        )
    except RuntimeError:
        journal.exception("Calcul isole en echec")
        raise ErreurAPI(
            503, "calcul_indisponible",
            "Le calcul isolé (processus limité par prlimit) a échoué. "
            "Le détail est dans le journal du serveur."
        ) from None
    except (TypeError, ValueError) as erreur:
        raise ErreurAPI(
            422, "variantes_impossibles", f"Variantes impossibles : {erreur}"
        ) from None
    finally:
        CALCULS.release()

    lignes = [variante.to_dict() for variante in variantes]
    creees, existantes = inserer_variantes(bank.db_path, lignes)

    return resultat(bank, lignes, creees, existantes)


# --- Assistant pedagogique ---

@functools.lru_cache(maxsize=1)
def assistant():
    """Programme DSPy optimise, charge une fois."""

    return PedagogicalQAService(optimized=True)


def repondre(domaine, passage, question):

    if not QUESTIONS.acquire(blocking=False):
        raise ErreurAPI(
            503, "serveur_occupe",
            "Une question est déjà en cours de traitement. Réessayez "
            "dans un instant."
        )

    try:

        try:
            return assistant().answer(domaine, passage, question)["answer"]

        except (TypeError, ValueError):
            # Entrees deja validees par la route : l'erreur vient de la
            # sortie du modele.
            journal.warning("Reponse de l'assistant rejetee", exc_info=True)
            raise ErreurAPI(
                502, "reponse_invalide",
                "L'assistant n'a pas produit de réponse exploitable. "
                "Reformulez la question ou réessayez."
            ) from None

        except ErreurAPI:
            raise

        except Exception:
            if modeles_installes() is None:
                raise ErreurAPI(
                    503, "ollama_injoignable",
                    "Ollama injoignable : lancez le service Ollama."
                ) from None
            journal.exception("Assistant en echec")
            raise ErreurAPI(
                502, "assistant_indisponible",
                "L'assistant n'a pas pu répondre. Le détail est dans le "
                "journal du serveur."
            ) from None

    finally:
        QUESTIONS.release()
