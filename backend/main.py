"""Application FastAPI d'EduForge AI.

Lancement : uvicorn backend.main:application --factory
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import APP_NAME

from backend.errors import installer_erreurs
from backend.routers import health
from backend.settings import Settings, load_settings


def create_app(settings: Settings) -> FastAPI:

    app = FastAPI(title=APP_NAME)

    app.state.settings = settings
    app.state.sonde_sandbox = health.SondeSandbox()

    installer_erreurs(app)

    # Ajoute en dernier : CORS enveloppe aussi les erreurs internes.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type"]
    )

    app.include_router(health.router)

    return app


def application() -> FastAPI:

    return create_app(load_settings())
