"""Extraction d'un support dans un processus limite.

Lance par backend.services.extraction sous prlimit. Lit le chemin du
fichier sur l'entree standard, ecrit le resultat en JSON sur la sortie.
"""

import json
import sys

from pathlib import Path


MAX_PAGES = 200


def refus(code, message):

    return {"ok": False, "code": code, "message": message}


def compter_pages(chemin):

    if chemin.suffix == ".pdf":

        import pymupdf

        with pymupdf.open(str(chemin)) as document:
            if document.needs_pass:
                return None
            return document.page_count

    from pptx import Presentation

    return len(Presentation(str(chemin)).slides)


def extraire(chemin):

    from tools.document_loader import load_document

    try:
        pages = compter_pages(chemin)
    except Exception:
        return refus(
            "fichier_illisible",
            "Fichier illisible : il est peut-être endommagé."
        )

    if pages is None:
        return refus(
            "pdf_protege",
            "PDF protégé par un mot de passe : "
            "retirez la protection avant l'import."
        )

    if pages > MAX_PAGES:
        return refus(
            "trop_de_pages",
            f"Document trop long : {pages} pages, "
            f"au plus {MAX_PAGES}."
        )

    try:
        document = load_document(chemin)
    except ValueError:
        return refus(
            "aucun_texte",
            "Aucun texte extractible : le document est peut-être "
            "une image numérisée. OCR non pris en charge."
        )
    except Exception:
        return refus(
            "fichier_illisible",
            "Fichier illisible : il est peut-être endommagé."
        )

    return {"ok": True, "document": document}


def main():

    chemin = Path(sys.stdin.read().strip())
    sys.stdout.write(json.dumps(extraire(chemin), ensure_ascii=False))


if __name__ == "__main__":
    main()
