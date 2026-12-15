import pymupdf
from pptx import Presentation

from config import COURSES_DIR


COURSES_DIR.mkdir(parents=True, exist_ok=True)

# Creation du PDF de test

pdf_path = COURSES_DIR / "cours_test_python.pdf"

pages = [
    (
        "Introduction a Python\n\n"
        "Python est un langage de programmation interprete.\n"
        "Une variable permet de stocker une valeur.\n"
        "Les types principaux sont int, float, str et bool."
    ),
    (
        "Structures conditionnelles\n\n"
        "La structure if permet de tester une condition.\n"
        "else execute un bloc alternatif.\n"
        "elif permet de tester une autre condition."
    ),
    (
        "Les boucles\n\n"
        "La boucle for parcourt une sequence.\n"
        "La boucle while se repete tant que "
        "sa condition est vraie.\n"
        "range(5) produit les entiers de 0 a 4."
    )
]

with pymupdf.open() as document:
    for text in pages:
        page = document.new_page()
        page.insert_text(
            (50, 60),
            text,
            fontsize=12
        )

    document.save(str(pdf_path))

print(f"[OK] PDF cree : {pdf_path.name}")


# Creation du PPTX de test

pptx_path = COURSES_DIR / "cours_test_ia.pptx"

presentation = Presentation()

slides = [
    (
        "Introduction a l'intelligence artificielle",
        "L'intelligence artificielle permet aux machines "
        "de realiser des taches intelligentes."
    ),
    (
        "Apprentissage automatique",
        "L'apprentissage supervise utilise des donnees "
        "etiquetees.\n"
        "L'apprentissage non supervise utilise "
        "des donnees non etiquetees."
    ),
    (
        "Evaluation des modeles",
        "L'accuracy mesure la proportion "
        "de predictions correctes.\n"
        "Le F1-score combine precision et rappel."
    )
]

for title, content in slides:
    slide = presentation.slides.add_slide(
        presentation.slide_layouts[1]
    )

    slide.shapes.title.text = title
    slide.placeholders[1].text = content

presentation.save(str(pptx_path))

print(f"[OK] PPTX cree : {pptx_path.name}")
print("[OK] Supports pedagogiques de test disponibles")
