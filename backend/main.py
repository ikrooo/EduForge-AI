"""Application FastAPI d'EduForge AI.

Lancement : uvicorn backend.main:application --factory
"""

import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import APP_NAME

from backend.errors import REPONSES_ERREUR, installer_erreurs
from backend.routers import auth, contents, documents, health
from backend.security import LimiteCorps, VerificationOrigine
from backend.settings import Settings, load_settings
from backend.store import Store


def create_app(settings: Settings) -> FastAPI:

    app = FastAPI(title=APP_NAME, responses=REPONSES_ERREUR)

    app.state.settings = settings
    app.state.sonde_sandbox = health.SondeSandbox()
    app.state.store = Store(settings.db_path)
    app.state.horloge = time.time

    installer_erreurs(app)
    app.add_middleware(LimiteCorps)
    app.add_middleware(
        VerificationOrigine, frontend_origin=settings.frontend_origin,
        allowed_hosts=settings.allowed_hosts
    )

    # Ajoute en dernier : CORS enveloppe aussi les erreurs internes.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"]
    )

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(documents.router)
    app.include_router(contents.router)

    return app


def application() -> FastAPI:

    return create_app(load_settings())
