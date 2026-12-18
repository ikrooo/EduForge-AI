"""Creation d'un compte au clavier : aucun compte n'existe par defaut.

    python -m backend.create_user <identifiant> --role enseignant --nom "Mme X"
"""

import argparse
import getpass
import sys

from pathlib import Path

from backend.settings import load_settings
from backend.store import ROLES, Store


LONGUEUR_MIN = 12


def main(arguments=None, saisir=getpass.getpass):

    lecteur = argparse.ArgumentParser(
        prog="python -m backend.create_user",
        description="Crée un compte EduForge AI."
    )
    lecteur.add_argument("username")
    lecteur.add_argument("--role", required=True, choices=ROLES)
    lecteur.add_argument("--nom", default="", help="nom affiché")
    lecteur.add_argument("--base", type=Path, help="base SQLite")

    options = lecteur.parse_args(arguments)

    try:
        mot_de_passe = saisir("Mot de passe : ")
        confirmation = saisir("Confirmation : ")
    except (KeyboardInterrupt, EOFError):
        print("\nCréation annulée.", file=sys.stderr)
        return 1

    if len(mot_de_passe.strip()) < LONGUEUR_MIN:
        print(
            f"Refusé : au moins {LONGUEUR_MIN} caractères "
            "hors espaces.",
            file=sys.stderr
        )
        return 1

    if confirmation != mot_de_passe:
        print(
            "Refusé : les deux saisies ne correspondent pas.",
            file=sys.stderr
        )
        return 1

    store = Store(options.base or load_settings().db_path)

    try:
        user = store.create_user(
            options.username, options.nom, options.role, mot_de_passe
        )
    except ValueError as erreur:
        print(f"Refusé : {erreur}", file=sys.stderr)
        return 1

    print(f"Compte « {user.username} » créé ({user.role}).")

    return 0


if __name__ == "__main__":
    sys.exit(main())
