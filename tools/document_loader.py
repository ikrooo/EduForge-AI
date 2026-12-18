import re
from pathlib import Path

import pymupdf
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


SUPPORTED_FORMATS = {".pdf", ".pptx"}


def clean_text(text: str, preserve_layout: bool = False) -> str:
    """Nettoie le texte sans supprimer sa structure.

    Avec preserve_layout, le retrait en debut de ligne est garde :
    il porte le sens d'un programme Python.
    """

    text = text.replace("\x00", "")

    if preserve_layout:
        text = re.sub(r"(?<=\S)[ \t]+", " ", text)
        text = re.sub(r"[ \t]+\n", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)

        return text.strip("\n").rstrip()

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def page_text_with_layout(page) -> str:
    """Texte d'une page, retrait des lignes reconstitue.

    Un PDF place souvent une ligne en retrait par sa position, sans
    caractere espace : le retrait est deduit de l'abscisse de la
    ligne et de la largeur moyenne de ses caracteres.
    """

    lines = []

    for block in page.get_text("dict", sort=True)["blocks"]:
        for line in block.get("lines", []):
            text = "".join(span["text"] for span in line["spans"])

            if text.strip():
                lines.append((line["bbox"][0], line["bbox"][2], text))

    if not lines:
        return ""

    margin = min(x0 for x0, _, _ in lines)
    result = []

    for x0, x1, text in lines:
        width = (x1 - x0) / max(len(text), 1)
        spaces = len(text) - len(text.lstrip(" "))
        indent = round((x0 - margin) / width) if width else 0
        result.append(" " * (spaces + indent) + text.lstrip(" "))

    return "\n".join(result)


def extract_pdf(path: Path, preserve_layout: bool = False) -> list[dict]:
    """Extrait le texte de chaque page d'un PDF."""

    sections = []

    with pymupdf.open(str(path)) as document:
        if document.needs_pass:
            raise ValueError("Le PDF est protege par un mot de passe.")

        for number, page in enumerate(document, start=1):
            if preserve_layout:
                text = clean_text(
                    page_text_with_layout(page), preserve_layout=True
                )
            else:
                text = clean_text(page.get_text(sort=True))

            if text:
                sections.append({
                    "source": path.name,
                    "type": "page",
                    "number": number,
                    "text": text
                })

    return sections


def shape_texts(shapes) -> list[str]:
    """Textes et tableaux des formes, y compris dans les groupes."""

    texts = []

    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            texts.extend(shape_texts(shape.shapes))
            continue

        if shape.has_text_frame:
            texts.append(shape.text)

        if shape.has_table:
            for row in shape.table.rows:
                texts.append(
                    " | ".join(
                        cell.text for cell in row.cells
                    )
                )

    return texts


def extract_pptx(path: Path, preserve_layout: bool = False) -> list[dict]:
    """Extrait le texte et les tableaux des diapositives."""

    presentation = Presentation(str(path))
    sections = []

    for number, slide in enumerate(
        presentation.slides, start=1
    ):
        text = clean_text(
            "\n".join(shape_texts(slide.shapes)), preserve_layout
        )

        if text:
            sections.append({
                "source": path.name,
                "type": "slide",
                "number": number,
                "text": text
            })

    return sections


def load_document(
    file_path: str | Path, preserve_layout: bool = False
) -> dict:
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
        sections = extract_pdf(path, preserve_layout)
    else:
        sections = extract_pptx(path, preserve_layout)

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
