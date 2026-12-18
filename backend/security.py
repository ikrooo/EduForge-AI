"""Session courante, roles et controle de l'origine."""

from fastapi import Depends, Request

from backend.errors import ErreurAPI, reponse_erreur
from backend.store import User


COOKIE_SESSION = "eduforge_session"
METHODES_SURES = {"GET", "HEAD", "OPTIONS"}


def current_user(request: Request) -> User:

    jeton = request.cookies.get(COOKIE_SESSION)

    user = jeton and request.app.state.store.session_user(
        jeton, request.app.state.horloge()
    )

    if not user:
        raise ErreurAPI(401, "non_authentifie", "Connexion requise.")

    return user


def require_role(*roles: str):

    def verifier(user: User = Depends(current_user)) -> User:

        if user.role not in roles:
            raise ErreurAPI(
                403, "droits_insuffisants",
                "Droits insuffisants pour cette action."
            )

        return user

    return verifier


class VerificationOrigine:
    """Refuse une ecriture envoyee par un autre site (CSRF).

    Complete le cookie SameSite=Strict. Une requete sans en-tete
    Origin (curl, scripts) n'est pas concernee : elle ne porte pas
    la session d'un navigateur a l'insu de l'utilisateur.
    """

    def __init__(self, app, frontend_origin):

        self.app = app
        self.frontend_origin = frontend_origin

    async def __call__(self, scope, receive, send):

        if (
            scope["type"] == "http"
            and scope["method"] not in METHODES_SURES
        ):

            entetes = dict(scope["headers"])
            origine = entetes.get(b"origin", b"").decode("latin-1")
            hote = entetes.get(b"host", b"").decode("latin-1")

            autorisees = {
                self.frontend_origin, f"{scope['scheme']}://{hote}"
            }

            if origine and origine not in autorisees:

                await reponse_erreur(
                    403, "origine_refusee",
                    "Requête refusée : origine non autorisée."
                )(scope, receive, send)

                return

        await self.app(scope, receive, send)
