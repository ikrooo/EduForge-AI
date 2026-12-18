"""Application FastAPI : sante, CORS et erreurs uniformes."""

import asyncio
import logging

import pytest

from pydantic import BaseModel, ConfigDict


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


def test_route_signale_une_sandbox_defaillante(client):

    from backend.routers.health import SondeSandbox

    client.app.state.sonde_sandbox = SondeSandbox(
        executer=lambda code: FausseExecution(
            status="isolation_unavailable", isolation_active=False
        )
    )

    r = client.get("/api/health")

    assert r.status_code == 200
    assert r.json()["sandbox"] is False


# --- CORS ---

def test_cors_accepte_le_frontend(client):

    r = client.get("/api/health", headers={"Origin": ORIGINE})

    assert r.headers["access-control-allow-origin"] == ORIGINE


def test_cors_refuse_origine_inconnue(client):

    r = client.get(
        "/api/health", headers={"Origin": "http://autre.test"}
    )

    assert "access-control-allow-origin" not in r.headers


@pytest.mark.parametrize("methode", ["POST", "PUT", "PATCH", "DELETE"])
def test_cors_autorise_les_ecritures_json_avec_session(client, methode):

    r = client.options("/api/health", headers={
        "Origin": ORIGINE,
        "Access-Control-Request-Method": methode,
        "Access-Control-Request-Headers": "content-type"
    })

    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == ORIGINE
    assert r.headers["access-control-allow-credentials"] == "true"


@pytest.mark.parametrize("origine", [
    "http://localhost:5173", "http://127.0.0.1:5173",
    "http://[::1]:5173", "https://eduforge.example.org"
])
def test_origine_valide_acceptee(tmp_path, origine):

    from backend.settings import Settings

    assert Settings(
        db_path=tmp_path / "t.db",
        upload_dir=tmp_path,
        frontend_origin=origine
    ).frontend_origin == origine


@pytest.mark.parametrize("origine", [
    "*", "", "localhost:5173", "null", "http://localhost:5173/page",
    # Formes que le navigateur n'envoie jamais : CORS echouerait sans bruit.
    "http://localhost:5173?x", "http://LOCALHOST:5173",
    "http://localhost:abc"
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


def test_erreur_metier_garde_son_code_et_son_message(client):

    from backend.errors import ErreurAPI

    @client.app.get("/api/essai")
    def essai():
        raise ErreurAPI(
            429, "trop_de_tentatives", "Réessayez dans 5 minutes.",
            headers={"Retry-After": "300"}
        )

    r = client.get("/api/essai")

    assert r.status_code == 429
    assert r.json() == {
        "code": "trop_de_tentatives",
        "message": "Réessayez dans 5 minutes."
    }
    assert r.headers["retry-after"] == "300"


def test_erreur_du_framework_sans_texte_anglais(client):

    from fastapi import HTTPException

    @client.app.get("/api/essai")
    def essai():
        raise HTTPException(400, "There was an error in /app/x.py")

    r = client.get("/api/essai")

    assert r.status_code == 400
    assert r.json() == {
        "code": "erreur_http",
        "message": "La requête n'a pas pu être traitée."
    }


class Identifiants(BaseModel):

    model_config = ConfigDict(extra="forbid")

    nom: str
    age: int
    notes: dict[str, int] = {}


def test_openapi_decrit_les_erreurs_reellement_envoyees(client):

    @client.app.post("/api/essai")
    def essai(corps: Identifiants):
        return {}

    schema = client.get("/openapi.json").json()
    reponses = schema["paths"]["/api/essai"]["post"]["responses"]

    assert "HTTPValidationError" not in schema["components"]["schemas"]
    assert set(reponses) == {"200", "4XX", "5XX"}

    for statut in ("4XX", "5XX"):
        assert reponses[statut]["content"]["application/json"][
            "schema"
        ] == {"$ref": "#/components/schemas/Erreur"}

    assert set(
        schema["components"]["schemas"]["Erreur"]["properties"]
    ) == {"code", "message"}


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


@pytest.mark.parametrize("corps", [
    {"nom": "A", "age": 1, "motdepasse-secret-123": 1},
    {"nom": "A", "age": 1, "notes": {"motdepasse-secret-123": "x"}},
])
def test_requete_invalide_sans_cle_recue(client, corps):

    @client.app.post("/api/essai")
    def essai(corps: Identifiants):
        return {}

    r = client.post("/api/essai", json=corps)

    assert r.status_code == 422
    assert "secret" not in r.text


def test_message_de_taille_bornee(client):

    @client.app.post("/api/essai")
    def essai(corps: dict[str, int]):
        return {}

    r = client.post(
        "/api/essai",
        json={f"{i}" + "a" * 5000: "x" for i in range(50)}
    )

    assert r.status_code == 422
    assert len(r.text) < 600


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


def executer_sous_le_middleware(application):
    """Appel ASGI direct, pour observer ce qui remonte au serveur."""

    from backend.errors import ErreursInternes

    envoyes = []

    async def recevoir():
        return {"type": "http.disconnect"}

    async def envoyer(message):
        envoyes.append(message)

    scope = {"type": "http", "method": "GET", "path": "/essai"}

    asyncio.run(
        ErreursInternes(application)(scope, recevoir, envoyer)
    )

    return envoyes


def test_panne_apres_le_debut_de_la_reponse_remonte_au_serveur(caplog):

    async def flux(scope, receive, send):
        await send({
            "type": "http.response.start", "status": 200, "headers": []
        })
        raise RuntimeError("coupure")

    with pytest.raises(RuntimeError, match="coupure"):
        executer_sous_le_middleware(flux)

    # Uvicorn la journalise deja : pas de doublon.
    assert caplog.records == []


def test_client_parti_n_est_pas_une_panne(caplog):

    from starlette.requests import ClientDisconnect

    async def televersement(scope, receive, send):
        raise ClientDisconnect()

    assert executer_sous_le_middleware(televersement) == []
    assert caplog.records == []
