import json

from config import COURSES_DIR, RESULTS_DIR
from tools.document_loader import load_document
from tools.chunker import chunk_document


def main():

    doc = load_document(COURSES_DIR / "cours_reel.pdf")
    chunks = chunk_document(doc)

    assert doc["section_count"] == 7

    keywords = [
        "variable",
        "range",
        "while",
        "dictionnaire",
        "return",
        "moyenne"
    ]

    bloom_levels = [
        "Mémoriser",
        "Comprendre",
        "Appliquer",
        "Analyser",
        "Évaluer",
        "Créer"
    ]

    print("=" * 60)
    print("    EDUFORGE AI - VERIFICATION DU CONTENU")
    print("=" * 60)

    print("\n[1] Notions de programmation Python")

    for keyword in keywords:
        assert keyword.casefold() in doc["full_text"].casefold()
        print(f"[OK] Notion retrouvee : {keyword}")

    print("\n[2] Referentiel pedagogique")

    page7 = next(
        section["text"]
        for section in doc["sections"]
        if section["number"] == 7
    )

    for level in bloom_levels:
        assert level.casefold() in page7.casefold()
        print(f"[OK] Niveau cognitif : {level}")

    print("\n[3] Verification des passages")

    assert all(
        0 < c["word_count"] <= 250
        for c in chunks
    )

    assert len(chunks) == len({
        c["chunk_id"] for c in chunks
    })

    print(f"[OK] Pages extraites : {doc['section_count']}/7")
    print(f"[OK] Nombre de mots : {doc['word_count']}")
    print(f"[OK] Passages generes : {len(chunks)}")
    print("[OK] Taille des passages respectee")
    print("[OK] Identifiants uniques")

    results = {
        "document": doc["filename"],
        "document_type": "support pedagogique synthetique",
        "pages": doc["section_count"],
        "words": doc["word_count"],
        "chunks": len(chunks),
        "verified_keywords": keywords,
        "verified_bloom_levels": bloom_levels,
        "status": "passed"
    }

    output = RESULTS_DIR / "course_content_validation.json"

    output.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("\n[OK] Resultats sauvegardes en JSON")
    print("=" * 60)
    print("       CONTENU PEDAGOGIQUE VALIDE")
    print("=" * 60)


if __name__ == "__main__":
    main()
