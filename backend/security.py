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


def nom_hote(hote):
    """localhost:8010 -> localhost ; [::1]:8010 -> [::1]."""

    hote = hote.strip().lower()

    if hote.startswith("["):
        return hote.split("]")[0] + "]"

    return hote.split(":")[0]


class VerificationOrigine:
    """Refuse les requetes d'un autre site.

    - Hote inconnu : refuse, contre le rebinding DNS (un site etranger
      dont le nom pointe vers 127.0.0.1).
    - Ecriture avec une origine etrangere : refusee (CSRF), en plus du
      cookie SameSite=Strict. Une requete sans en-tete Origin (curl,
      scripts) ne porte pas la session d'un navigateur a son insu.
    """

    def __init__(self, app, frontend_origin, allowed_hosts):

        self.app = app
        self.frontend_origin = frontend_origin
        self.allowed_hosts = set(allowed_hosts)

    async def __call__(self, scope, receive, send):

        if scope["type"] == "http":

            entetes = dict(scope["headers"])
            hote = entetes.get(b"host", b"").decode("latin-1")

            if nom_hote(hote) not in self.allowed_hosts:

                await reponse_erreur(
                    400, "hote_refuse",
                    "Requête refusée : nom d'hôte non autorisé."
                )(scope, receive, send)

                return

        if (
            scope["type"] == "http"
            and scope["method"] not in METHODES_SURES
        ):

            origine = entetes.get(b"origin", b"").decode("latin-1")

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
