"""Variantes et assistant pedagogique par l'API (lot 13.6)."""

import threading

import pytest

from database.connection import connect
from database.importer import import_existing_results
from database.repository import QuestionBank
from tests.conftest import connecter, creer_compte
from tests.test_api_contents import (  # noqa: F401 (fixture banque)
    PRATIQUE,
    QCM_DEFECTUEUX,
    QCM_SAIN,
    banque,
    simuler_verification,
    verifier
)
from tests.test_api_jobs import attendre


@pytest.fixture
def auteur(banque, connexion):

    return connexion("auteur")


def demander(client, identifiant, **corps):

    return client.post(f"/api/contents/{identifiant}/variantes", json={
        "type": "option_shuffle", "nombre": 3, "graine": 7, **corps
    })


def variantes_de(client, identifiant, type_=None):

    params = {"original_id": identifiant}
    if type_:
        params["type"] = type_

    return client.get("/api/variants", params=params).json()


class FauxReformulateur:
    """Reformulations deterministes, sans Ollama."""

    erreur = None
    pendant = None

    def __init__(self, *args, **kwargs):

        self.appels = 0

    def generate(self, item):

        from tools.semantic_variants import (
            build_semantic_variant,
            get_statement
        )

        if self.erreur is not None:
            raise self.erreur

        if FauxReformulateur.pendant is not None:
            FauxReformulateur.pendant()

        self.appels += 1
        lettre = "ABCDEFGHIJ"[self.appels - 1]

        return build_semantic_variant(
            item, f"Reformulation {lettre} : {get_statement(item)}"
        )


@pytest.fixture
def reformulateur(monkeypatch):

    import backend.services.variants as service

    FauxReformulateur.erreur = None
    FauxReformulateur.pendant = None
    monkeypatch.setattr(service, "SemanticVariantService", FauxReformulateur)

    return FauxReformulateur


# --- Permutations ---

def test_permutations_immediates(auteur):

    avant = len(variantes_de(auteur, QCM_SAIN, "option_shuffle"))

    r = demander(auteur, QCM_SAIN)

    assert r.status_code == 201, r.text
    corps = r.json()
    assert corps["creees"] + corps["existantes"] == 3
    assert len(corps["variantes"]) == 3
    assert all(v["statut"] == "pending_review" for v in corps["variantes"])
    assert len(variantes_de(
        auteur, QCM_SAIN, "option_shuffle"
    )) == avant + corps["creees"]


def test_bonne_reponse_suivie(auteur):

    original = auteur.get(f"/api/contents/{QCM_SAIN}").json()["contenu"]
    bonne = original["content"][
        "option_" + original["content"]["correct_answer"].lower()
    ]

    for variante in demander(auteur, QCM_SAIN).json()["variantes"]:
        contenu = auteur.get(
            f"/api/variants/{variante['variant_id']}"
        ).json()["contenu"]["content"]["content"]
        lettre = contenu["correct_answer"].lower()
        assert contenu[f"option_{lettre}"] == bonne


def test_permutations_reproductibles(auteur):

    premiere = demander(auteur, QCM_SAIN).json()
    seconde = demander(auteur, QCM_SAIN).json()

    assert seconde["creees"] == 0
    assert seconde["existantes"] == 3
    assert [v["variant_id"] for v in seconde["variantes"]] == [
        v["variant_id"] for v in premiere["variantes"]
    ]


def test_graine_differente_sans_conflit(auteur):

    for graine in range(5):
        r = demander(auteur, QCM_SAIN, graine=graine, nombre=10)
        assert r.status_code == 201, r.text


def test_original_avec_anomalie_bloquante(auteur):

    r = demander(auteur, QCM_DEFECTUEUX)

    assert r.status_code == 409
    assert r.json()["code"] == "original_defectueux"


@pytest.mark.parametrize("statut", ["incorrect", "ambiguous"])
def test_original_verifie_faux(auteur, monkeypatch, statut):

    simuler_verification(monkeypatch, statut)
    verifier(auteur, QCM_SAIN)

    r = demander(auteur, QCM_SAIN)

    assert r.status_code == 409
    assert r.json()["code"] == "original_defectueux"


def test_permutation_d_un_exercice(auteur):

    r = demander(auteur, PRATIQUE)

    assert r.status_code == 422
    assert r.json()["code"] == "permutation_impossible"


def test_original_inconnu(auteur):

    assert demander(auteur, "QCM-absent").status_code == 404


@pytest.mark.parametrize("corps", [
    {"nombre": 0}, {"nombre": 11}, {"type": "numeric"}, {"graine": "x"},
    {"inconnu": True}
])
def test_demande_invalide(auteur, corps):

    assert demander(auteur, QCM_SAIN, **corps).status_code == 422


# --- Reformulations ---

def test_reformulations_en_tache(auteur, reformulateur):

    r = demander(auteur, QCM_SAIN, type="semantic", nombre=2)

    assert r.status_code == 202, r.text
    fin = attendre(auteur, r.json()["job_id"])

    assert fin["statut"] == "succeeded", fin
    assert len(fin["resultat"]["variantes"]) == 2

    semantiques = variantes_de(auteur, QCM_SAIN, "semantic")
    nouvelles = [
        v for v in semantiques
        if v["variant_id"] in fin["resultat"]["variantes"]
    ]

    assert len(nouvelles) == 2
    assert all(v["equivalence_demontree"] is False for v in nouvelles)
    assert all(v["statut"] == "pending_review" for v in nouvelles)


def test_reformulations_toutes_rejetees(auteur, reformulateur):

    reformulateur.erreur = ValueError("Donnees numeriques modifiees.")

    r = demander(auteur, QCM_SAIN, type="semantic", nombre=2)
    fin = attendre(auteur, r.json()["job_id"])

    assert fin["statut"] == "failed"
    assert fin["erreur"]["code"] == "aucune_reformulation_valide"


def test_reformulation_ollama_indisponible(
    client_sans_ollama, reformulateur
):

    client = client_sans_ollama
    import_existing_results(QuestionBank(client.app.state.settings.db_path))
    creer_compte(client, "auteur1", "auteur")
    assert connecter(client, "auteur1").status_code == 200
    reformulateur.erreur = ConnectionError("Connection refused")

    r = demander(client, QCM_SAIN, type="semantic", nombre=1)
    fin = attendre(client, r.json()["job_id"])

    assert fin["statut"] == "failed"
    assert fin["erreur"]["code"] == "ollama_injoignable"


@pytest.mark.parametrize("changement", [
    "UPDATE contents SET status = 'rejected' WHERE content_id = ?",
    "UPDATE contents SET fingerprint = 'modifie' WHERE content_id = ?"
])
def test_original_modifie_pendant_la_reformulation(
    auteur, reformulateur, changement
):

    db_path = auteur.app.state.settings.db_path

    def modifier():
        with connect(db_path) as connexion:
            connexion.execute(changement, (QCM_SAIN,))

    reformulateur.pendant = modifier
    avant = len(variantes_de(auteur, QCM_SAIN, "semantic"))

    r = demander(auteur, QCM_SAIN, type="semantic", nombre=1)
    fin = attendre(auteur, r.json()["job_id"])

    assert fin["statut"] == "failed"
    assert fin["erreur"]["code"] in {"original_modifie", "original_rejete"}
    assert len(variantes_de(auteur, QCM_SAIN, "semantic")) == avant


def test_reformulation_d_un_original_defectueux(auteur, reformulateur):

    r = demander(auteur, QCM_DEFECTUEUX, type="semantic", nombre=1)

    assert r.status_code == 409


# --- Variantes numeriques ---

def test_modeles_numeriques(auteur):

    modeles = auteur.get("/api/variantes/modeles").json()

    assert "linear_equation" in {m["template_id"] for m in modeles}
    assert all("expression" not in m for m in modeles)


def test_variantes_numeriques(auteur):

    r = auteur.post("/api/variantes/numeriques", json={
        "template_id": "linear_equation", "nombre": 2, "graine": 3
    })

    assert r.status_code == 201, r.text
    variantes = r.json()["variantes"]
    assert len(variantes) == 2
    assert {v["variant_type"] for v in variantes} == {"numeric"}
    assert all(v["template_id"] == "linear_equation" for v in variantes)
    assert all(v["statut"] == "pending_review" for v in variantes)


def test_modele_inconnu(auteur):

    r = auteur.post("/api/variantes/numeriques", json={
        "template_id": "inconnu", "nombre": 1
    })

    assert r.status_code == 404
    assert r.json()["code"] == "modele_inconnu"


# --- Assistant ---

class FauxAssistant:

    erreur = None
    entree = None
    relache = None

    def __init__(self, *args, **kwargs):
        pass

    def answer(self, domain, passage, question):

        if FauxAssistant.entree is not None:
            FauxAssistant.entree.set()
            FauxAssistant.relache.wait(10)
        if FauxAssistant.erreur is not None:
            raise FauxAssistant.erreur

        # Forme reelle de PedagogicalQAService.answer.
        return {
            "domain": domain,
            "answer": f"Réponse ({domain}) à : {question}",
            "optimized": True,
            "status": "generated",
            "human_validation_required": True
        }


@pytest.fixture
def assistant(monkeypatch):

    import backend.services.variants as service

    FauxAssistant.erreur = None
    FauxAssistant.entree = None
    FauxAssistant.relache = None
    monkeypatch.setattr(service, "PedagogicalQAService", FauxAssistant)
    service.assistant.cache_clear()

    yield FauxAssistant

    service.assistant.cache_clear()


def poser(client, **corps):

    return client.post("/api/assistant/reponse", json={
        "domaine": "python",
        "passage": "Une boucle for parcourt une séquence.",
        "question": "Que fait une boucle for ?",
        **corps
    })


def test_assistant(auteur, assistant):

    r = poser(auteur)

    assert r.status_code == 200, r.text
    assert r.json()["reponse"] == (
        "Réponse (python) à : Que fait une boucle for ?"
    )
    assert r.json()["validation_humaine_requise"] is True


def test_assistant_reponse_inexploitable(auteur, assistant):

    assistant.erreur = ValueError("Placeholder non remplace dans la reponse.")

    r = poser(auteur)

    assert r.status_code == 502
    assert r.json()["code"] == "reponse_invalide"
    assert "Placeholder" not in r.json()["message"]


@pytest.mark.parametrize("corps", [
    {"domaine": "astrologie"},
    {"question": "   "},
    {"passage": "x" * 12001},
    {"question": "x" * 2001}
])
def test_assistant_demande_invalide(auteur, assistant, corps):

    assert poser(auteur, **corps).status_code == 422


def test_assistant_ollama_indisponible(client_sans_ollama, assistant):

    client = client_sans_ollama
    creer_compte(client, "auteur1", "auteur")
    assert connecter(client, "auteur1").status_code == 200
    assistant.erreur = ConnectionError("Connection refused")

    r = poser(client)

    assert r.status_code == 503
    assert r.json()["code"] == "ollama_injoignable"


def test_assistant_une_question_a_la_fois(auteur, assistant):

    assistant.entree = threading.Event()
    assistant.relache = threading.Event()
    reponses = []

    fil = threading.Thread(target=lambda: reponses.append(poser(auteur)))
    fil.start()
    assert assistant.entree.wait(10)

    seconde = poser(auteur)
    assistant.relache.set()
    fil.join(20)

    assert seconde.status_code == 503
    assert seconde.json()["code"] == "serveur_occupe"
    assert reponses[0].status_code == 200


def test_sans_session(client):

    assert client.post("/api/assistant/reponse", json={}).status_code == 401
    assert client.post(
        "/api/variantes/numeriques", json={}
    ).status_code == 401


def test_base_anterieure_accepte_les_reformulations(tmp_path):

    import sqlite3

    from backend.store import Store

    chemin = tmp_path / "ancienne.db"
    Store(chemin)

    # Table jobs telle que creee par le lot 13.5.
    with sqlite3.connect(chemin) as brute:
        brute.execute("PRAGMA foreign_keys = OFF")
        sql = brute.execute(
            "SELECT sql FROM sqlite_master WHERE name = 'jobs'"
        ).fetchone()[0]
        brute.execute("DROP TABLE jobs")
        brute.execute(sql.replace(", 'reformulation'", ""))

    store = Store(chemin)
    utilisateur = store.create_user("auteur1", "Auteur", "auteur", "x" * 12)

    with sqlite3.connect(chemin) as brute:
        brute.execute(
            "INSERT INTO jobs (job_id, kind, user_id, params_json, status, "
            "created_at) VALUES ('JOB-r', 'reformulation', ?, '{}', "
            "'queued', 0)",
            (utilisateur.user_id,)
        )
