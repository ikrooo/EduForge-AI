"""Fixtures communes aux tests de l'API."""

import json
import socket
import threading

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import config


MODELES_ATTENDUS = ["qwen2.5:3b", "llama3.2:3b"]


class FauxOllama:
    """Serveur HTTP local qui repond comme /api/tags d'Ollama."""

    def __init__(self):

        self.modeles = list(MODELES_ATTENDUS)
        self.statut = 200
        self.corps = None

        parent = self

        class Reponse(BaseHTTPRequestHandler):

            def do_GET(self):

                corps = parent.corps

                if corps is None:
                    corps = json.dumps({
                        "models": [
                            {"name": nom} for nom in parent.modeles
                        ]
                    })

                statut = (
                    parent.statut if self.path == "/api/tags" else 404
                )

                self.send_response(statut)
                self.end_headers()
                self.wfile.write(corps.encode("utf-8"))

            def log_message(self, *args):
                pass

        self.serveur = ThreadingHTTPServer(("127.0.0.1", 0), Reponse)
        self.url = f"http://127.0.0.1:{self.serveur.server_port}"

        threading.Thread(
            target=self.serveur.serve_forever,
            kwargs={"poll_interval": 0.01},
            daemon=True
        ).start()

    def arreter(self):

        self.serveur.shutdown()
        self.serveur.server_close()


@pytest.fixture
def faux_ollama():

    serveur = FauxOllama()
    yield serveur
    serveur.arreter()


@pytest.fixture
def port_ferme():

    with socket.socket() as prise:
        prise.bind(("127.0.0.1", 0))
        return prise.getsockname()[1]


def creer_client(monkeypatch, tmp_path, url_ollama):

    from fastapi.testclient import TestClient

    from backend.main import create_app
    from backend.settings import Settings

    # Valeurs fixes : les tests ne dependent pas du .env local.
    monkeypatch.setattr(config, "OLLAMA_BASE_URL", url_ollama)
    monkeypatch.setattr(config, "OLLAMA_MODEL", MODELES_ATTENDUS[0])
    monkeypatch.setattr(
        config, "OLLAMA_SOLVER_MODEL", MODELES_ATTENDUS[1]
    )

    settings = Settings(
        db_path=tmp_path / "test.db",
        upload_dir=tmp_path / "uploads",
        frontend_origin="http://localhost:5173",
        allowed_hosts=("testserver", "localhost")
    )

    return TestClient(
        create_app(settings),
        raise_server_exceptions=False
    )


@pytest.fixture
def client(monkeypatch, tmp_path, faux_ollama):

    return creer_client(monkeypatch, tmp_path, faux_ollama.url)


@pytest.fixture
def client_sans_ollama(monkeypatch, tmp_path, port_ferme):

    return creer_client(
        monkeypatch, tmp_path, f"http://127.0.0.1:{port_ferme}"
    )


MOT_DE_PASSE = "correct-cheval-pile-agrafe"


def creer_compte(client, username, role, mot_de_passe=MOT_DE_PASSE):
    """Compte cree directement en base, comme le ferait create_user."""

    return client.app.state.store.create_user(
        username, f"Compte {username}", role, mot_de_passe
    )


def connecter(client, username, mot_de_passe=MOT_DE_PASSE):

    return client.post("/api/auth/login", json={
        "username": username, "password": mot_de_passe
    })


@pytest.fixture
def connexion(client):
    """Fabrique : client connecte avec le role demande."""

    def fabrique(role="auteur", username=None):

        username = username or f"{role}1"
        creer_compte(client, username, role)
        assert connecter(client, username).status_code == 200
        return client

    return fabrique
