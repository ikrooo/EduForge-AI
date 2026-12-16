"""Erreurs uniformes : {"code", "message"}, sans detail interne."""

import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException
from starlette.requests import ClientDisconnect


journal = logging.getLogger("eduforge.api")

ERREURS_HTTP = {
    404: ("introuvable", "Ressource introuvable."),
    405: ("methode_non_autorisee", "Méthode non autorisée."),
}

ERREUR_HTTP_AUTRE = (
    "erreur_http", "La requête n'a pas pu être traitée."
)

MAX_CHAMPS = 5
MAX_NOM_CHAMP = 40


class Erreur(BaseModel):
    """Corps de toute reponse d'erreur, decrit tel quel dans OpenAPI."""

    code: str
    message: str


REPONSES_ERREUR = {
    "4XX": {"model": Erreur, "description": "Requête refusée"},
    "5XX": {"model": Erreur, "description": "Erreur du serveur"},
}


class ErreurAPI(Exception):
    """Refus volontaire, avec un message destine a l'utilisateur.

    A utiliser a la place de HTTPException, dont le texte n'est pas
    transmis : il peut venir du framework, en anglais.
    """

    def __init__(self, statut, code, message, headers=None):

        super().__init__(message)

        self.statut = statut
        self.code = code
        self.message = message
        self.headers = headers


def reponse_erreur(statut, code, message, headers=None):

    return JSONResponse(
        {"code": code, "message": message},
        status_code=statut,
        headers=headers
    )


async def erreur_api(request, erreur):

    return reponse_erreur(
        erreur.statut, erreur.code, erreur.message, erreur.headers
    )


async def erreur_http(request, erreur):

    code, message = ERREURS_HTTP.get(
        erreur.status_code, ERREUR_HTTP_AUTRE
    )

    return reponse_erreur(
        erreur.status_code, code, message, erreur.headers
    )


async def requete_invalide(request, erreur):

    # Ni valeur recue, ni cle inconnue ou imbriquee : elles peuvent
    # contenir un mot de passe. Seul le champ declare est nomme.
    champs = sorted({
        detail["loc"][1][:MAX_NOM_CHAMP]
        for detail in erreur.errors()
        if detail["type"] != "extra_forbidden"
        and len(detail["loc"]) > 1
        and isinstance(detail["loc"][1], str)
    })[:MAX_CHAMPS]

    message = "Requête invalide."

    if champs:
        message += f" Champs concernés : {', '.join(champs)}."

    return reponse_erreur(422, "requete_invalide", message)


class ErreursInternes:
    """Transforme une exception imprevue en reponse 500 neutre.

    Place sous le middleware CORS : le gestionnaire 500 de Starlette
    s'execute au-dessus, et le navigateur masquerait alors la reponse.
    """

    def __init__(self, app):

        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        reponse_commencee = False

        async def envoyer(message):

            nonlocal reponse_commencee

            if message["type"] == "http.response.start":
                reponse_commencee = True

            await send(message)

        try:

            await self.app(scope, receive, envoyer)

        except ClientDisconnect:

            # Envoi annule par l'utilisateur : personne a qui repondre.
            return

        except Exception:

            # Trop tard pour repondre : le serveur journalise et coupe.
            if reponse_commencee:
                raise

            journal.exception(
                "Erreur interne sur %s %s",
                scope["method"], scope["path"]
            )

            await reponse_erreur(
                500, "erreur_interne", "Erreur interne du serveur."
            )(scope, receive, send)


def installer_erreurs(app: FastAPI):

    app.add_exception_handler(ErreurAPI, erreur_api)
    app.add_exception_handler(HTTPException, erreur_http)
    app.add_exception_handler(RequestValidationError, requete_invalide)
    app.add_middleware(ErreursInternes)
