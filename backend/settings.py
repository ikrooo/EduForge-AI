"""Reglages de l'API, lus une seule fois au demarrage."""

import os
import re

from dataclasses import dataclass
from pathlib import Path

from config import DATA_DIR
from database.connection import DATABASE_PATH


# Forme exacte envoyee par les navigateurs : minuscules, sans chemin.
ORIGINE_VALIDE = re.compile(
    r"https?://([a-z0-9.-]+|\[[0-9a-f:]+\])(:[0-9]{1,5})?"
)


@dataclass(frozen=True)
class Settings:

    db_path: Path
    upload_dir: Path
    frontend_origin: str
    session_hours: int = 8
    max_upload_mb: int = 20
    # Vrai derriere HTTPS ; en local, le site est servi en HTTP.
    cookie_secure: bool = False
    # Noms d'hote acceptes (en-tete Host) : protege du rebinding DNS.
    allowed_hosts: tuple[str, ...] = ("localhost", "127.0.0.1", "[::1]")

    def __post_init__(self):

        # "*" laisserait n'importe quel site appeler l'API
        # avec la session de l'utilisateur.
        if not ORIGINE_VALIDE.fullmatch(self.frontend_origin):
            raise ValueError(
                "EDUFORGE_FRONTEND_ORIGIN doit être une origine "
                "complète, par exemple http://localhost:5173."
            )


def load_settings() -> Settings:

    origine = os.getenv(
        "EDUFORGE_FRONTEND_ORIGIN", "http://localhost:5173"
    )

    hotes = os.getenv("EDUFORGE_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]")

    return Settings(
        db_path=DATABASE_PATH,
        upload_dir=DATA_DIR / "uploads",
        frontend_origin=origine.rstrip("/"),
        cookie_secure=os.getenv("EDUFORGE_COOKIE_SECURE", "0").lower()
        in {"1", "true", "oui", "yes"},
        allowed_hosts=tuple(
            hote.strip().lower() for hote in hotes.split(",")
            if hote.strip()
        )
    )
