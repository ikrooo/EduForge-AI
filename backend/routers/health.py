"""Etat de l'API, d'Ollama et de la sandbox."""

import threading
import time

import requests

from fastapi import APIRouter, Request
from pydantic import BaseModel

import config

from tools.python_sandbox import execute_python


DELAI_OLLAMA = 2
DUREE_CACHE_SANDBOX = 60

router = APIRouter(prefix="/api", tags=["sante"])


class Sante(BaseModel):

    api: bool
    ollama: bool
    modeles_manquants: list[str]
    sandbox: bool


class SondeSandbox:
    """Execute reellement print(1), au plus une fois par minute."""

    def __init__(self, executer=execute_python, horloge=time.monotonic):

        self.executer = executer
        self.horloge = horloge
        self.verrou = threading.Lock()
        self.resultat = None
        self.expiration = 0.0

    def disponible(self) -> bool:

        with self.verrou:

            if (
                self.resultat is None
                or self.horloge() >= self.expiration
            ):

                r = self.executer("print(1)")

                self.resultat = (
                    r.status == "success"
                    and r.isolation_active
                    and r.stdout == "1\n"
                )
                self.expiration = (
                    self.horloge() + DUREE_CACHE_SANDBOX
                )

            return self.resultat


def modeles_installes():
    """Noms des modeles, ou None si Ollama ne repond pas."""

    try:

        reponse = requests.get(
            f"{config.OLLAMA_BASE_URL.rstrip('/')}/api/tags",
            timeout=DELAI_OLLAMA
        )
        reponse.raise_for_status()

        return {
            modele["name"] for modele in reponse.json()["models"]
        }

    except (requests.RequestException, KeyError, TypeError):

        return None


def nom_complet(modele):

    return modele if ":" in modele else f"{modele}:latest"


@router.get("/health", response_model=Sante)
def sante(request: Request):

    installes = modeles_installes()

    requis = dict.fromkeys(
        [config.OLLAMA_MODEL, config.OLLAMA_SOLVER_MODEL]
    )

    return Sante(
        api=True,
        ollama=installes is not None,
        modeles_manquants=[
            modele for modele in requis
            if nom_complet(modele) not in (installes or set())
        ],
        sandbox=request.app.state.sonde_sandbox.disponible()
    )
