"""Taches longues : analyse et generation par l'API (lot 13.5)."""

import threading
import time

import pytest

from config import COURSES_DIR
from database.connection import connect
from tests.conftest import connecter, creer_client, creer_compte
from tests.test_graph_integration import (  # noqa: F401 (fixtures)
    analysis,
    mocked_agents,
    qcm,
    review_template
)


COURS = COURSES_DIR / "cours_reel.pdf"
TERMINAUX = {"succeeded", "failed", "cancelled", "interrupted"}


@pytest.fixture
def auteur(connexion):

    return connexion("auteur")


def importer(client):

    r = client.post(
        "/api/documents",
        params={"nom": "cours_reel.pdf", "droits_confirmes": "true"},
        content=COURS.read_bytes(),
        headers={"Content-Type": "application/octet-stream"}
    )
    assert r.status_code in (200, 201), r.text

    return r.json()["document_id"]


def generer(client, document_id, **options):

    r = client.post("/api/generation", json={
        "document_id": document_id,
        "objectif": 1,
        "type": "qcm",
        "difficulte": "Intermédiaire",
        **options
    })
    assert r.status_code == 202, r.text

    return r.json()["job_id"]


def tache(client, job_id, **params):

    r = client.get(f"/api/jobs/{job_id}", params=params)
    assert r.status_code == 200, r.text

    return r.json()


def attendre(client, job_id, etats=TERMINAUX, delai=60):

    fin = time.monotonic() + delai

    while True:
        etat = tache(client, job_id)
        if etat["statut"] in etats:
            return etat
        assert time.monotonic() < fin, etat
        time.sleep(0.05)


def bloquer_generation(mocked_agents, qcm):
    """Le generateur attend un signal : la tache reste en cours."""

    entree = threading.Event()
    relache = threading.Event()

    def generation(*args, **kwargs):
        entree.set()
        relache.wait(20)
        return qcm

    mocked_agents["generator"].side_effect = generation

    return entree, relache


# --- Generation ---

def test_generation_complete(mocked_agents, auteur):

    from backend.services.generation import critiques

    document_id = importer(auteur)
    fin = attendre(auteur, generer(auteur, document_id))

    assert fin["statut"] == "succeeded", fin
    resultat = fin["resultat"]
    assert resultat["deja_existant"] is False
    assert resultat["statut_workflow"] == "accepted_pending_verification"

    detail = auteur.get(f"/api/contents/{resultat['content_id']}").json()

    assert detail["statut"] == "pending_review"
    assert detail["rapport"]["a_jour"] is True
    assert detail["rapport"]["statut"] == "verified"
    assert detail["rapport_difficulte"] is not None
    assert len(critiques(
        auteur.app.state.settings.db_path, resultat["content_id"]
    )) == 1

    etapes = [e["etape"] for e in fin["evenements"]]
    for etape in ("select", "generate", "evaluate", "verify", "finalize"):
        assert etape in etapes


def test_analyse_reutilisee(mocked_agents, auteur):

    document_id = importer(auteur)

    for _ in range(2):
        assert attendre(
            auteur, generer(auteur, document_id)
        )["statut"] == "succeeded"

    assert mocked_agents["analyzer"].call_count == 1


def test_analyse_seule(mocked_agents, auteur, analysis):

    document_id = importer(auteur)

    assert auteur.get(
        f"/api/documents/{document_id}/objectifs"
    ).json()["code"] == "analyse_absente"

    r = auteur.post(f"/api/documents/{document_id}/analyse")
    assert r.status_code == 202
    assert attendre(auteur, r.json()["job_id"])["statut"] == "succeeded"

    objectifs = auteur.get(
        f"/api/documents/{document_id}/objectifs"
    ).json()["objectifs"]

    assert len(objectifs) == len(analysis["objectives"])
    assert objectifs[1]["concept"] == analysis["objectives"][1]["concept"]

    # Deuxieme demande : analyse reutilisee.
    r = auteur.post(f"/api/documents/{document_id}/analyse")
    fin = attendre(auteur, r.json()["job_id"])

    assert fin["resultat"]["reutilisee"] is True
    assert mocked_agents["analyzer"].call_count == 1


def test_ollama_indisponible(mocked_agents, client_sans_ollama):

    client = client_sans_ollama
    creer_compte(client, "auteur1", "auteur")
    assert connecter(client, "auteur1").status_code == 200

    mocked_agents["analyzer"].side_effect = ConnectionError(
        "Connection refused"
    )

    fin = attendre(client, generer(client, importer(client)))

    assert fin["statut"] == "failed"
    assert fin["erreur"]["code"] == "ollama_injoignable"
    assert "Ollama injoignable" in fin["erreur"]["message"]
    assert client.get("/api/health").status_code == 200


def test_echec_d_un_agent(mocked_agents, auteur):

    mocked_agents["generator"].side_effect = RuntimeError("Réponse vide")

    fin = attendre(auteur, generer(auteur, importer(auteur)))

    assert fin["statut"] == "failed"
    assert fin["erreur"]["code"] == "generation_echouee"
    assert "generate" in fin["erreur"]["message"]


def test_erreur_interne(mocked_agents, auteur, monkeypatch):

    import backend.services.generation as generation

    def panne(*args, **kwargs):
        raise RuntimeError("detail interne")

    monkeypatch.setattr(generation, "enregistrer_generation", panne)

    fin = attendre(auteur, generer(auteur, importer(auteur)))

    assert fin["statut"] == "failed"
    assert fin["erreur"]["code"] == "erreur_interne"
    assert "detail interne" not in fin["erreur"]["message"]


def test_doublon_genere(mocked_agents, auteur):

    document_id = importer(auteur)

    premier = attendre(auteur, generer(auteur, document_id))["resultat"]
    second = attendre(auteur, generer(auteur, document_id))["resultat"]

    assert premier["deja_existant"] is False
    assert second["deja_existant"] is True
    assert second["content_id"] == premier["content_id"]
    assert len(auteur.get("/api/contents").json()) == 1


# --- File de taches ---

def test_un_seul_traitement(mocked_agents, auteur, qcm):

    intervalles = []

    def generation_lente(*args, **kwargs):
        debut = time.monotonic()
        time.sleep(0.3)
        intervalles.append((debut, time.monotonic()))
        return qcm

    mocked_agents["generator"].side_effect = generation_lente
    document_id = importer(auteur)

    taches = [generer(auteur, document_id) for _ in range(2)]
    fins = [attendre(auteur, job_id) for job_id in taches]

    assert [fin["statut"] for fin in fins] == ["succeeded"] * 2
    assert intervalles[0][1] <= intervalles[1][0]
    assert fins[0]["termine_le"] <= fins[1]["commence_le"]


def test_annulation(mocked_agents, auteur, qcm):

    entree, relache = bloquer_generation(mocked_agents, qcm)
    job_id = generer(auteur, importer(auteur))
    assert entree.wait(20)

    r = auteur.post(f"/api/jobs/{job_id}/annuler")

    assert r.status_code == 200
    assert r.json()["statut"] == "running"
    assert r.json()["annulation_demandee"] is True

    relache.set()
    fin = attendre(auteur, job_id)

    assert fin["statut"] == "cancelled"
    assert auteur.get("/api/contents").json() == []
    mocked_agents["critic"].assert_not_called()


def test_annulation_en_attente(mocked_agents, auteur, qcm):

    entree, relache = bloquer_generation(mocked_agents, qcm)
    document_id = importer(auteur)
    premiere = generer(auteur, document_id)
    assert entree.wait(20)
    seconde = generer(auteur, document_id)

    r = auteur.post(f"/api/jobs/{seconde}/annuler")

    assert r.json()["statut"] == "cancelled"

    relache.set()

    assert attendre(auteur, premiere)["statut"] == "succeeded"
    assert attendre(auteur, seconde)["statut"] == "cancelled"
    assert mocked_agents["generator"].call_count == 1

    r = auteur.post(f"/api/jobs/{seconde}/annuler")

    assert r.status_code == 409
    assert r.json()["code"] == "tache_terminee"


def test_trois_taches_par_utilisateur(mocked_agents, auteur, qcm):

    entree, relache = bloquer_generation(mocked_agents, qcm)
    document_id = importer(auteur)
    taches = [generer(auteur, document_id) for _ in range(3)]
    assert entree.wait(20)

    r = auteur.post("/api/generation", json={"document_id": document_id})

    assert r.status_code == 429
    assert r.json()["code"] == "trop_de_taches"

    for job_id in taches[1:]:
        auteur.post(f"/api/jobs/{job_id}/annuler")
    relache.set()
    attendre(auteur, taches[0])


def test_file_pleine(tmp_path):

    from backend.errors import ErreurAPI
    from backend.services.jobs import JobRunner
    from backend.store import Store

    store = Store(tmp_path / "file.db")
    utilisateurs = [
        store.create_user(f"auteur{n}", "Auteur", "auteur", "x" * 12)
        for n in range(7)
    ]
    relache = threading.Event()

    def executeur(tache):
        relache.wait(20)
        return {}

    runner = JobRunner(store.db_path, {"analyse": executeur})

    for n in range(20):
        runner.submit("analyse", {}, utilisateurs[n // 3])

    with pytest.raises(ErreurAPI) as erreur:
        runner.submit("analyse", {}, utilisateurs[6])

    assert erreur.value.statut == 429
    assert erreur.value.code == "file_pleine"

    relache.set()
    runner.attendre(30)


def test_redemarrage(monkeypatch, tmp_path, faux_ollama):

    client = creer_client(monkeypatch, tmp_path, faux_ollama.url)
    utilisateur = creer_compte(client, "auteur1", "auteur")

    with connect(client.app.state.settings.db_path) as connexion:
        for job_id, statut in (("JOB-a", "running"), ("JOB-b", "queued")):
            connexion.execute(
                "INSERT INTO jobs (job_id, kind, user_id, params_json, "
                "status, created_at) VALUES (?, 'analyse', ?, ?, ?, ?)",
                (
                    job_id, utilisateur.user_id,
                    '{"document_id": "DOC-absent"}', statut, time.time()
                )
            )

    # Nouveau demarrage sur la meme base.
    client = creer_client(monkeypatch, tmp_path, faux_ollama.url)
    assert connecter(client, "auteur1").status_code == 200

    interrompue = tache(client, "JOB-a")

    assert interrompue["statut"] == "interrupted"
    assert interrompue["erreur"]["code"] == "tache_interrompue"

    # La tache en attente est reprise ; son document n'existe pas.
    reprise = attendre(client, "JOB-b")

    assert reprise["statut"] == "failed"
    assert reprise["erreur"]["code"] == "document_introuvable"


# --- Consultation et droits ---

def test_evenements_apres(mocked_agents, auteur):

    fin = attendre(auteur, generer(auteur, importer(auteur)))
    sequences = [e["seq"] for e in fin["evenements"]]

    assert sequences == sorted(sequences)
    assert len(set(sequences)) == len(sequences)

    suite = tache(auteur, fin["job_id"], apres=sequences[2])["evenements"]

    assert [e["seq"] for e in suite] == sequences[3:]


def test_tache_d_un_autre(mocked_agents, auteur, connexion):

    job_id = generer(auteur, importer(auteur))
    attendre(auteur, job_id)

    autre = connexion("auteur", "auteur2")

    assert autre.get(f"/api/jobs/{job_id}").json()["code"] == (
        "tache_introuvable"
    )
    assert autre.post(f"/api/jobs/{job_id}/annuler").status_code == 404
    assert job_id not in [t["job_id"] for t in autre.get(
        "/api/jobs"
    ).json()]

    enseignant = connexion("enseignant")

    assert enseignant.get(f"/api/jobs/{job_id}").status_code == 200


def test_liste_des_taches(mocked_agents, auteur):

    job_id = generer(auteur, importer(auteur))
    attendre(auteur, job_id)

    taches = auteur.get("/api/jobs").json()

    assert [t["job_id"] for t in taches] == [job_id]
    assert "evenements" not in taches[0]


def test_document_inconnu(auteur):

    r = auteur.post("/api/generation", json={"document_id": "DOC-absent"})

    assert r.status_code == 404
    assert r.json()["code"] == "document_introuvable"

    r = auteur.post("/api/documents/DOC-absent/analyse")

    assert r.status_code == 404


@pytest.mark.parametrize("corps", [
    {"type": "poeme"},
    {"difficulte": "Extrême"},
    {"objectif": -1},
    {"corrections_max": 9},
    {"inconnu": 1}
])
def test_parametres_invalides(auteur, corps):

    r = auteur.post(
        "/api/generation", json={"document_id": "DOC-x", **corps}
    )

    assert r.status_code == 422


def test_objectif_hors_limites(mocked_agents, auteur):

    document_id = importer(auteur)
    attendre(auteur, auteur.post(
        f"/api/documents/{document_id}/analyse"
    ).json()["job_id"])

    r = auteur.post(
        "/api/generation", json={"document_id": document_id, "objectif": 99}
    )

    assert r.status_code == 422
    assert r.json()["code"] == "objectif_inconnu"


def test_sans_session(client):

    assert client.post("/api/generation", json={}).status_code == 401
    assert client.get("/api/jobs").status_code == 401


def test_decoupage_identique_au_chargement(auteur):
    """Passages refaits depuis la base : memes que load_document."""

    from backend.services.generation import document_pour_decoupage
    from tools.chunker import chunk_document
    from tools.document_loader import load_document

    document_id = importer(auteur)
    document = document_pour_decoupage(
        auteur.app.state.settings.db_path, document_id
    )

    assert chunk_document(document) == chunk_document(load_document(COURS))


# --- Robustesse de la file ---

def runner_seul(tmp_path, executeurs):

    from backend.services.jobs import JobRunner
    from backend.store import Store

    store = Store(tmp_path / "file.db")
    utilisateur = store.create_user("auteur1", "Auteur", "auteur", "x" * 12)

    return store, utilisateur, JobRunner(store.db_path, executeurs)


def pauses_courtes(monkeypatch):

    import backend.services.jobs as jobs

    monkeypatch.setattr(jobs, "PAUSES", (0.01, 0.01, 0.01), raising=False)


def test_fin_enregistree_malgre_un_verrou_passager(tmp_path, monkeypatch):

    import sqlite3

    import backend.services.jobs as jobs

    def executeur(tache):
        raise jobs.EchecTache("analyse_echouee", "Échec.")

    store, utilisateur, runner = runner_seul(tmp_path, {"analyse": executeur})
    vrai = jobs.ajouter_evenement
    pannes = []

    def evenement_fragile(connexion, job_id, etape, *args):
        if etape == "failed" and len(pannes) < 2:
            pannes.append(etape)
            raise sqlite3.OperationalError("database is locked")
        return vrai(connexion, job_id, etape, *args)

    monkeypatch.setattr(jobs, "ajouter_evenement", evenement_fragile)
    pauses_courtes(monkeypatch)

    job_id = runner.submit("analyse", {}, utilisateur)
    runner.attendre(30)

    assert len(pannes) == 2
    assert runner.detail(job_id)["statut"] == "failed"


def test_fin_perdue_ne_laisse_pas_la_tache_en_cours(tmp_path, monkeypatch):

    import sqlite3

    import backend.services.jobs as jobs
    from backend.errors import ErreurAPI

    def executeur(tache):
        raise jobs.EchecTache("analyse_echouee", "Échec.")

    store, utilisateur, runner = runner_seul(tmp_path, {"analyse": executeur})
    vrai = jobs.ajouter_evenement

    def evenement_casse(connexion, job_id, etape, *args):
        if etape == "failed":
            raise sqlite3.OperationalError("disk I/O error")
        return vrai(connexion, job_id, etape, *args)

    monkeypatch.setattr(jobs, "ajouter_evenement", evenement_casse)
    pauses_courtes(monkeypatch)

    job_id = runner.submit("analyse", {}, utilisateur)
    runner.attendre(30)
    fin = runner.detail(job_id)

    assert fin["statut"] == "interrupted"
    assert fin["erreur"]["code"] == "tache_interrompue"

    with pytest.raises(ErreurAPI) as erreur:
        runner.annuler(job_id)

    assert erreur.value.statut == 409


def test_file_reprise_apres_une_erreur_de_base(tmp_path, monkeypatch):

    import sqlite3

    store, utilisateur, runner = runner_seul(
        tmp_path, {"analyse": lambda tache: {"ok": True}}
    )
    vrai = runner.prendre
    pannes = []

    def prendre_fragile():
        if not pannes:
            pannes.append(1)
            raise sqlite3.OperationalError("database is locked")
        return vrai()

    monkeypatch.setattr(runner, "prendre", prendre_fragile)
    pauses_courtes(monkeypatch)

    job_id = runner.submit("analyse", {}, utilisateur)
    runner.attendre(30)

    assert pannes == [1]
    assert runner.detail(job_id)["statut"] == "succeeded"


def test_second_runner_n_interrompt_pas_une_tache_vivante(tmp_path):

    from backend.services.jobs import JobRunner

    entree, relache = threading.Event(), threading.Event()

    def executeur(tache):
        entree.set()
        relache.wait(20)
        return {}

    store, utilisateur, premier = runner_seul(
        tmp_path, {"analyse": executeur}
    )
    job_id = premier.submit("analyse", {}, utilisateur)
    assert entree.wait(10)

    second = JobRunner(store.db_path, {"analyse": executeur})
    pendant = second.detail(job_id)["statut"]

    relache.set()
    premier.attendre(30)

    assert pendant == "running"
    assert premier.detail(job_id)["statut"] == "succeeded"


def test_une_tache_a_la_fois_entre_deux_runners(tmp_path):

    from backend.services.jobs import JobRunner

    entree, relache = threading.Event(), threading.Event()
    verrou = threading.Lock()
    compte = {"actives": 0, "maximum": 0}

    def executeur(tache):
        with verrou:
            compte["actives"] += 1
            compte["maximum"] = max(compte["maximum"], compte["actives"])
        entree.set()
        relache.wait(20)
        with verrou:
            compte["actives"] -= 1
        return {}

    store, utilisateur, premier = runner_seul(
        tmp_path, {"analyse": executeur}
    )
    second = JobRunner(store.db_path, {"analyse": executeur})

    a = premier.submit("analyse", {}, utilisateur)
    assert entree.wait(10)
    b = second.submit("analyse", {}, utilisateur)
    second.attendre(5)
    pendant = second.detail(b)["statut"]

    relache.set()
    premier.attendre(30)
    second.attendre(30)

    assert pendant == "queued"
    assert premier.detail(a)["statut"] == "succeeded"
    assert premier.detail(b)["statut"] == "succeeded"
    assert compte["maximum"] == 1


def test_runner_mort_interrompu(tmp_path):

    from backend.services.jobs import JobRunner, dossier_presence

    store, utilisateur, premier = runner_seul(
        tmp_path, {"analyse": lambda tache: {}}
    )
    dossier = dossier_presence(store.db_path)
    dossier.mkdir(exist_ok=True)
    (dossier / "RUN-mort.lock").write_text("")

    with connect(store.db_path) as connexion:
        connexion.execute(
            "INSERT INTO jobs (job_id, kind, user_id, params_json, status, "
            "created_at, runner_id) VALUES "
            "('JOB-mort', 'analyse', ?, '{}', 'running', ?, 'RUN-mort')",
            (utilisateur.user_id, time.time())
        )

    second = JobRunner(store.db_path, {"analyse": lambda tache: {}})

    assert second.detail("JOB-mort")["statut"] == "interrupted"
    assert not (dossier / "RUN-mort.lock").exists()


def test_base_anterieure_migree(tmp_path):

    import sqlite3

    from backend.store import Store

    chemin = tmp_path / "ancienne.db"
    Store(chemin)
    with sqlite3.connect(chemin) as brute:
        brute.execute("ALTER TABLE jobs DROP COLUMN runner_id")

    Store(chemin)

    with sqlite3.connect(chemin) as brute:
        colonnes = {c[1] for c in brute.execute("PRAGMA table_info(jobs)")}

    assert "runner_id" in colonnes


def test_avis_du_critique_par_l_api(mocked_agents, auteur):

    fin = attendre(auteur, generer(auteur, importer(auteur)))
    content_id = fin["resultat"]["content_id"]

    r = auteur.get(f"/api/contents/{content_id}/critiques")

    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["decision"]
    assert auteur.get("/api/contents/QCM-absent/critiques").status_code == 404
