"""Application FastAPI d'EduForge AI.

Lancement : uvicorn backend.main:application --factory
"""

import time

from functools import partial

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import APP_NAME

from backend.errors import REPONSES_ERREUR, installer_erreurs
from backend.routers import (
    analytics, auth, contents, documents, exports, health, jobs, variants
)
from backend.security import LimiteCorps, VerificationOrigine
from backend.services import generation
from backend.services import variants as service_variantes
from backend.services.jobs import JobRunner
from backend.settings import Settings, load_settings
from backend.store import Store


def create_app(settings: Settings) -> FastAPI:

    app = FastAPI(title=APP_NAME, responses=REPONSES_ERREUR)

    app.state.settings = settings
    app.state.sonde_sandbox = health.SondeSandbox()
    app.state.store = Store(settings.db_path)
    app.state.horloge = time.time
    app.state.taches = JobRunner(settings.db_path, {
        "analyse": partial(
            generation.executer_analyse, db_path=settings.db_path
        ),
        "generation": partial(
            generation.executer_generation, db_path=settings.db_path
        ),
        "reformulation": partial(
            service_variantes.executer_reformulation,
            db_path=settings.db_path
        )
    })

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
    app.include_router(jobs.router)
    app.include_router(variants.router)
    app.include_router(exports.router)
    app.include_router(analytics.router)

    return app


def application() -> FastAPI:

    return create_app(load_settings())
