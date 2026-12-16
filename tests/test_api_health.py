"""Application FastAPI : sante, CORS et erreurs uniformes."""

import logging

import pytest

from pydantic import BaseModel


ORIGINE = "http://localhost:5173"


# --- Sante ---

def test_sante_complete(client):

    r = client.get("/api/health")

    assert r.status_code == 200
    assert r.json() == {
        "api": True,
        "ollama": True,
        "modeles_manquants": [],
        "sandbox": True
    }


def test_sante_sans_ollama(client_sans_ollama):

    r = client_sans_ollama.get("/api/health")

    assert r.status_code == 200
    assert r.json()["ollama"] is False
    assert r.json()["modeles_manquants"] == [
        "qwen2.5:3b", "llama3.2:3b"
    ]


def test_sante_signale_un_modele_absent(client, faux_ollama):

    faux_ollama.modeles = ["qwen2.5:3b", "llama3.2:1b"]

    r = client.get("/api/health").json()

    assert r["ollama"] is True
    assert r["modeles_manquants"] == ["llama3.2:3b"]


def test_modele_sans_etiquette_vaut_latest(
    client, faux_ollama, monkeypatch
):

    monkeypatch.setattr("config.OLLAMA_MODEL", "mistral")
    faux_ollama.modeles = ["mistral:latest", "llama3.2:3b"]

    assert client.get("/api/health").json()["modeles_manquants"] == []


@pytest.mark.parametrize("statut, corps", [
    (500, None),
    (200, "<html>autre service</html>"),
    (200, "[]"),
    (200, '{"models": [{"taille": 1}]}'),
])
def test_reponse_ollama_inattendue(client, faux_ollama, statut, corps):

    faux_ollama.statut = statut
    faux_ollama.corps = corps

    r = client.get("/api/health")

    assert r.status_code == 200
    assert r.json()["ollama"] is False


# --- Sonde de la sandbox ---

class FausseExecution:

    def __init__(self, status="success", isolation_active=True, stdout="1\n"):

        self.status = status
        self.isolation_active = isolation_active
        self.stdout = stdout


def test_sonde_sandbox_gardee_60_secondes():

    from backend.routers.health import SondeSandbox

    appels = []
    heure = [1000.0]

    def executer(code):
        appels.append(code)
        return FausseExecution()

    sonde = SondeSandbox(executer=executer, horloge=lambda: heure[0])

    assert sonde.disponible() is True
    heure[0] += 59
    assert sonde.disponible() is True
    assert len(appels) == 1

    heure[0] += 2
    assert sonde.disponible() is True
    assert len(appels) == 2


@pytest.mark.parametrize("resultat", [
    FausseExecution(status="isolation_unavailable", isolation_active=False),
    FausseExecution(isolation_active=False),
    FausseExecution(stdout=""),
])
def test_sandbox_defaillante_reste_visible(resultat):

    from backend.routers.health import SondeSandbox

    assert SondeSandbox(
        executer=lambda code: resultat
    ).disponible() is False


# --- CORS ---

def test_cors_accepte_le_frontend(client):

    r = client.get("/api/health", headers={"Origin": ORIGINE})

    assert r.headers["access-control-allow-origin"] == ORIGINE


def test_cors_refuse_origine_inconnue(client):

    r = client.get(
        "/api/health", headers={"Origin": "http://autre.test"}
    )

    assert "access-control-allow-origin" not in r.headers


@pytest.mark.parametrize("origine", [
    "*", "", "localhost:5173", "null", "http://localhost:5173/page"
])
def test_origine_invalide_refusee(tmp_path, origine):

    from backend.settings import Settings

    with pytest.raises(ValueError, match="EDUFORGE_FRONTEND_ORIGIN"):
        Settings(
            db_path=tmp_path / "t.db",
            upload_dir=tmp_path,
            frontend_origin=origine
        )


# --- Erreurs uniformes ---

def test_route_inconnue(client):

    r = client.get("/api/inconnue")

    assert r.status_code == 404
    assert r.json() == {
        "code": "introuvable",
        "message": "Ressource introuvable."
    }


def test_methode_non_autorisee(client):

    r = client.post("/api/health")

    assert r.status_code == 405
    assert r.json() == {
        "code": "methode_non_autorisee",
        "message": "Méthode non autorisée."
    }
    assert r.headers["allow"] == "GET"


class Identifiants(BaseModel):

    nom: str
    age: int


def test_requete_invalide_sans_valeur_recue(client):

    @client.app.post("/api/essai")
    def essai(corps: Identifiants):
        return {}

    r = client.post(
        "/api/essai", json={"nom": "Alice", "age": "motdepasse123"}
    )

    assert r.status_code == 422
    assert r.json() == {
        "code": "requete_invalide",
        "message": "Requête invalide. Champs concernés : age."
    }


def test_json_mal_forme(client):

    @client.app.post("/api/essai")
    def essai(corps: Identifiants):
        return {}

    r = client.post("/api/essai", content="{", headers={
        "Content-Type": "application/json"
    })

    assert r.status_code == 422
    assert r.json() == {
        "code": "requete_invalide",
        "message": "Requête invalide."
    }


def test_panne_interne_sans_detail_et_lisible_par_le_frontend(
    client, caplog
):

    @client.app.get("/api/essai-panne")
    def panne():
        raise RuntimeError("/app/data/database/eduforge.db verrouillee")

    with caplog.at_level(logging.ERROR):
        r = client.get("/api/essai-panne", headers={"Origin": ORIGINE})

    assert r.status_code == 500
    assert r.json() == {
        "code": "erreur_interne",
        "message": "Erreur interne du serveur."
    }
    # Sans cet en-tete, le navigateur masque l'erreur au frontend.
    assert r.headers["access-control-allow-origin"] == ORIGINE
    # Le detail reste disponible dans les journaux du serveur.
    assert "eduforge.db verrouillee" in caplog.text
