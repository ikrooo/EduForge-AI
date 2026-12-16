"""Erreurs uniformes : {"code", "message"}, sans detail interne."""

import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


journal = logging.getLogger("eduforge.api")

ERREURS_HTTP = {
    404: ("introuvable", "Ressource introuvable."),
    405: ("methode_non_autorisee", "Méthode non autorisée."),
}

ERREUR_HTTP_AUTRE = (
    "erreur_http", "La requête n'a pas pu être traitée."
)


def reponse_erreur(statut, code, message, headers=None):

    return JSONResponse(
        {"code": code, "message": message},
        status_code=statut,
        headers=headers
    )


async def erreur_http(request, erreur):

    code, message = ERREURS_HTTP.get(
        erreur.status_code, ERREUR_HTTP_AUTRE
    )

    return reponse_erreur(
        erreur.status_code, code, message, erreur.headers
    )


async def requete_invalide(request, erreur):

    # Les valeurs recues ne sont jamais renvoyees :
    # elles peuvent contenir un mot de passe.
    champs = sorted({
        ".".join(str(partie) for partie in detail["loc"][1:])
        for detail in erreur.errors()
        if len(detail["loc"]) > 1 and isinstance(detail["loc"][1], str)
    })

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

        except Exception:

            journal.exception(
                "Erreur interne sur %s %s",
                scope["method"], scope["path"]
            )

            if reponse_commencee:
                raise

            await reponse_erreur(
                500, "erreur_interne", "Erreur interne du serveur."
            )(scope, receive, send)


def installer_erreurs(app: FastAPI):

    app.add_exception_handler(HTTPException, erreur_http)
    app.add_exception_handler(RequestValidationError, requete_invalide)
    app.add_middleware(ErreursInternes)
