"""Sauvegarde à chaud de la base SQLite.

    python -m evaluation.backup <fichier de destination>
"""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def sauvegarder(source, destination):
    """Copie cohérente même pendant une écriture (API de sauvegarde SQLite)."""
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(f"Le fichier existe déjà : {destination}")
    with closing(sqlite3.connect(source)) as a, closing(sqlite3.connect(destination)) as b:
        a.backup(b)
    return destination


if __name__ == "__main__":
    from backend.settings import load_settings

    print(sauvegarder(load_settings().db_path, sys.argv[1]))
