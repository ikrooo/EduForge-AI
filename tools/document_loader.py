import re
from pathlib import Path

import pymupdf
from pptx import Presentation


SUPPORTED_FORMATS = {".pdf", ".pptx"}


def clean_text(text: str) -> str:
    """Nettoie le texte sans supprimer sa structure."""

    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def extract_pdf(path: Path) -> list[dict]:
    """Extrait le texte de chaque page d'un PDF."""

    sections = []

    with pymupdf.open(str(path)) as document:
        if document.needs_pass:
            raise ValueError("Le PDF est protege par un mot de passe.")

        for number, page in enumerate(document, start=1):
            text = clean_text(page.get_text(sort=True))

            if text:
                sections.append({
                    "source": path.name,
                    "type": "page",
                    "number": number,
                    "text": text
                })

    return sections


def extract_pptx(path: Path) -> list[dict]:
    """Extrait le texte et les tableaux des diapositives."""

    presentation = Presentation(str(path))
    sections = []

    for number, slide in enumerate(
        presentation.slides, start=1
    ):
        texts = []

        for shape in slide.shapes:
            if shape.has_text_frame:
                texts.append(shape.text)

            if shape.has_table:
                for row in shape.table.rows:
                    texts.append(
                        " | ".join(
                            cell.text for cell in row.cells
                        )
                    )

        text = clean_text("\n".join(texts))

        if text:
            sections.append({
                "source": path.name,
                "type": "slide",
                "number": number,
                "text": text
            })

    return sections


def load_document(file_path: str | Path) -> dict:
    """Charge et structure un support pedagogique."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Fichier introuvable : {path}"
        )

    extension = path.suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise ValueError(
            "Format non supporte. Utilisez PDF ou PPTX."
        )

    if extension == ".pdf":
        sections = extract_pdf(path)
    else:
        sections = extract_pptx(path)

    if not sections:
        raise ValueError(
            "Aucun texte extractible dans le document."
        )

    full_text = "\n\n".join(
        f"[{section['type']} {section['number']}]\n"
        f"{section['text']}"
        for section in sections
    )

    return {
        "filename": path.name,
        "format": extension[1:].upper(),
        "section_count": len(sections),
        "word_count": sum(
            len(section["text"].split())
            for section in sections
        ),
        "sections": sections,
        "full_text": full_text
    }
