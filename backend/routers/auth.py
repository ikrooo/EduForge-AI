"""Connexion, deconnexion et profil."""

import threading

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from backend.errors import ErreurAPI
from backend.security import COOKIE_SESSION, current_user
from backend.store import User, normaliser


FENETRE_TENTATIVES = 5 * 60
MAX_ECHECS = 5

# Compter les echecs et reserver la tentative d'un seul tenant :
# sinon des envois simultanes passent tous avant le premier echec.
verrou_tentatives = threading.Lock()

# Argon2 utilise 64 Mo par verification : on en borne le nombre.
verifications = threading.BoundedSemaphore(4)

router = APIRouter(prefix="/api/auth", tags=["authentification"])


class Connexion(BaseModel):

    username: str = Field(max_length=100)
    password: str = Field(max_length=1000)


@router.post("/login", response_model=User)
def login(corps: Connexion, request: Request, response: Response):

    store = request.app.state.store
    settings = request.app.state.settings
    maintenant = request.app.state.horloge()

    with verrou_tentatives:

        echecs, premier = store.recent_failures(
            corps.username, maintenant - FENETRE_TENTATIVES
        )

        if echecs >= MAX_ECHECS:

            attente = int(premier + FENETRE_TENTATIVES - maintenant) + 1

            raise ErreurAPI(
                429, "trop_de_tentatives",
                "Trop de tentatives. Réessayez dans quelques minutes.",
                headers={"Retry-After": str(attente)}
            )

        # Compte comme un echec tant que la verification n'a pas reussi.
        store.record_failure(corps.username, maintenant)

    with verifications:
        user = store.authenticate(corps.username, corps.password)

    if user is None:

        # L'identifiant n'est nomme que s'il designe un compte :
        # sinon ce peut etre un mot de passe tape au mauvais endroit.
        cible = (
            normaliser(corps.username)
            if store.username_exists(corps.username)
            else "<inconnu>"
        )
        store.audit(None, "connexion_refusee", cible)

        raise ErreurAPI(
            401, "identifiants_incorrects",
            "Identifiant ou mot de passe incorrect."
        )

    store.clear_failures(user.username)

    # Une session presentee a la connexion n'est jamais reprise.
    ancien = request.cookies.get(COOKIE_SESSION)
    if ancien:
        store.delete_session(ancien)

    duree = settings.session_hours * 3600
    jeton = store.create_session(user.user_id, maintenant, duree)
    store.audit(user.user_id, "connexion", user.username)

    response.set_cookie(
        COOKIE_SESSION, jeton,
        max_age=duree, path="/", httponly=True,
        samesite="strict", secure=settings.cookie_secure
    )

    return user


@router.post("/logout", status_code=204)
def logout(request: Request, user: User = Depends(current_user)):

    request.app.state.store.delete_session(
        request.cookies[COOKIE_SESSION]
    )
    request.app.state.store.audit(user.user_id, "deconnexion")

    reponse = Response(status_code=204)
    reponse.delete_cookie(
        COOKIE_SESSION, path="/", httponly=True, samesite="strict",
        secure=request.app.state.settings.cookie_secure
    )

    return reponse


@router.get("/me", response_model=User)
def me(user: User = Depends(current_user)):

    return user
