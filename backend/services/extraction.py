"""Import d'un support : controle, extraction isolee, enregistrement."""

import hashlib
import json
import os
import re
import secrets
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import zipfile

from pathlib import Path

from backend.errors import ErreurAPI


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PRLIMIT = "/usr/bin/prlimit"

DUREE_MAX = 60
MEMOIRE_MAX = 1024 * 1024 * 1024
SORTIE_MAX = 32 * 1024 * 1024
DECOMPRESSE_MAX = 200 * 1024 * 1024
ENTREES_ZIP_MAX = 10_000
EXTRACTIONS_SIMULTANEES = 2

FORMATS = {".pdf": "pdf", ".pptx": "pptx"}

extractions = threading.BoundedSemaphore(EXTRACTIONS_SIMULTANEES)


def nom_affiche(nom):
    """Nom d'origine reduit a son dernier element : simple metadonnee."""

    nom = re.split(r"[\\/]", nom or "")[-1]
    nom = "".join(c for c in nom if c.isprintable()).strip()

    return nom[:200]


def refus_format(message="Format non pris en charge : PDF ou PPTX."):

    return ErreurAPI(415, "format_non_pris_en_charge", message)


def trop_volumineux():

    return ErreurAPI(
        413, "document_trop_volumineux",
        "Document trop volumineux une fois décompressé."
    )


def verifier_contenu(chemin, extension):
    """Le contenu doit correspondre a l'extension annoncee."""

    with open(chemin, "rb") as fichier:
        debut = fichier.read(8)

    if extension == ".pdf":
        if not debut.startswith(b"%PDF-"):
            raise refus_format(
                "Ce fichier n'est pas un PDF malgré son extension."
            )
        return

    if not debut.startswith(b"PK\x03\x04"):
        raise refus_format(
            "Ce fichier n'est pas une présentation PPTX."
        )

    try:
        with zipfile.ZipFile(chemin) as archive:
            entrees = archive.infolist()
    except zipfile.BadZipFile:
        raise refus_format(
            "Ce fichier n'est pas une présentation PPTX."
        ) from None

    noms = {entree.filename for entree in entrees}

    if not {"[Content_Types].xml", "ppt/presentation.xml"} <= noms:
        raise refus_format(
            "Ce fichier n'est pas une présentation PPTX."
        )

    # Tailles annoncees : zipfile ne decompresse jamais au-dela.
    if (
        len(entrees) > ENTREES_ZIP_MAX
        or sum(entree.file_size for entree in entrees) > DECOMPRESSE_MAX
    ):
        raise trop_volumineux()


def extraire(chemin):
    """Extraction dans un processus limite a 60 s et 1 Go."""

    if not (Path(PRLIMIT).is_file() and os.access(PRLIMIT, os.X_OK)):
        raise ErreurAPI(
            503, "isolation_indisponible",
            "Extraction impossible : l'isolation des processus "
            "n'est pas disponible sur ce serveur."
        )

    commande = [
        PRLIMIT,
        f"--cpu={DUREE_MAX}:{DUREE_MAX}",
        f"--as={MEMOIRE_MAX}:{MEMOIRE_MAX}",
        f"--fsize={SORTIE_MAX}:{SORTIE_MAX}",
        "--nofile=64:64",
        "--core=0:0",
        "--",
        sys.executable, "-B", "-m", "backend.services.extraction_worker"
    ]

    environnement = {
        "PATH": "/usr/bin:/bin",
        "PYTHONNOUSERSITE": "1",
        "OMP_NUM_THREADS": "1",
        "LC_ALL": "C.UTF-8"
    }

    with tempfile.TemporaryFile() as sortie, \
         tempfile.TemporaryFile() as erreurs:

        processus = subprocess.Popen(
            commande, cwd=PROJECT_ROOT, env=environnement,
            stdin=subprocess.PIPE, stdout=sortie, stderr=erreurs,
            start_new_session=True, close_fds=True
        )

        try:
            processus.communicate(
                str(chemin).encode("utf-8"), timeout=DUREE_MAX
            )
        except subprocess.TimeoutExpired:
            os.killpg(processus.pid, signal.SIGKILL)
            processus.wait()
            raise ErreurAPI(
                422, "extraction_trop_longue",
                "L'extraction a dépassé 60 secondes."
            ) from None

        sortie.seek(0)
        brut = sortie.read(SORTIE_MAX + 1)

    if processus.returncode != 0 or len(brut) > SORTIE_MAX:
        raise trop_volumineux()

    resultat = json.loads(brut.decode("utf-8"))

    if not resultat["ok"]:
        statut = 413 if resultat["code"] == "trop_de_pages" else 422
        raise ErreurAPI(statut, resultat["code"], resultat["message"])

    return resultat["document"]


def recevoir(flux, dossier, extension, limite):
    """Ecrit le flux dans un fichier temporaire du dossier des depots.

    Retourne (chemin, empreinte). Au-dela de la limite, rien ne reste.
    """

    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f".depot-{secrets.token_hex(8)}{extension}"
    empreinte = hashlib.sha256()
    taille = 0

    try:
        with open(chemin, "xb") as fichier:
            for morceau in flux:
                taille += len(morceau)

                if taille > limite:
                    raise ErreurAPI(
                        413, "fichier_trop_gros",
                        f"Fichier trop gros : au plus "
                        f"{limite // (1024 * 1024)} Mo."
                    )

                empreinte.update(morceau)
                fichier.write(morceau)
    except BaseException:
        chemin.unlink(missing_ok=True)
        raise

    return chemin, empreinte.hexdigest(), taille


def ingest(flux, filename, user, droits_confirmes, *, settings, bank, store):
    """Importe un support ; retourne (document_id, deja_importe)."""

    if not droits_confirmes:
        raise ErreurAPI(
            422, "droits_non_confirmes",
            "Confirmez que vous avez le droit d'utiliser ce support."
        )

    nom = nom_affiche(filename)
    extension = Path(nom).suffix.lower()

    if extension not in FORMATS:
        raise refus_format()

    temporaire, empreinte, taille = recevoir(
        flux, settings.upload_dir, extension,
        settings.max_upload_mb * 1024 * 1024
    )

    try:
        document_id = "DOC-" + empreinte[:16]

        if store.get_document(document_id):
            return document_id, True

        verifier_contenu(temporaire, extension)

        if not extractions.acquire(timeout=DUREE_MAX):
            raise ErreurAPI(
                503, "serveur_occupe",
                "Trop d'imports en cours. Réessayez dans une minute."
            )

        try:
            document = extraire(temporaire)
        finally:
            extractions.release()

        definitif = settings.upload_dir / f"{empreinte}{extension}"
        os.replace(temporaire, definitif)

        try:
            bank.add_document(document_id, nom, FORMATS[extension], {
                "sha256": empreinte,
                "taille_octets": taille,
                "sections": document["section_count"],
                "mots": document["word_count"],
                "importe_par": user.user_id,
                "importe_le": time.time(),
                "droits_confirmes": True
            })
        except sqlite3.IntegrityError:
            # Meme fichier importe au meme instant par un autre envoi.
            return document_id, True

        store.save_extraction(document_id, document["sections"])
        store.audit(user.user_id, "document_importe", document_id, {
            "nom": nom, "sha256": empreinte
        })

        return document_id, False

    finally:
        temporaire.unlink(missing_ok=True)
