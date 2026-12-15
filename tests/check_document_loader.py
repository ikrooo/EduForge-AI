import json

from config import COURSES_DIR, RESULTS_DIR
from tools.document_loader import load_document


def main():
    print("=" * 60)
    print("     EDUFORGE AI - EXTRACTION DES DOCUMENTS")
    print("=" * 60)

    test_cases = [
        (
            "cours_test_python.pdf",
            "page",
            "range(5)"
        ),
        (
            "cours_test_ia.pptx",
            "slide",
            "F1-score"
        )
    ]

    results = []

    for filename, section_type, expected_text in test_cases:

        document = load_document(
            COURSES_DIR / filename
        )

        assert document["section_count"] == 3
        assert expected_text in document["full_text"]
        assert all(
            s["type"] == section_type
            for s in document["sections"]
        )

        print(f"\nFichier : {filename}")
        print(f"Format  : {document['format']}")
        print(f"Mots    : {document['word_count']}")
        print(f"Sections extraites : {document['section_count']}")

        for section in document["sections"]:
            print(
                f"\n[{section['type'].upper()} "
                f"{section['number']}]"
            )
            print(section["text"][:150])

        print("\n[OK] Extraction et contenu verifies")

        results.append(document)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    output = RESULTS_DIR / "document_extraction.json"

    output.write_text(
        json.dumps(
            results,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n" + "-" * 60)
    print("[OK] Resultats sauvegardes en JSON")
    print(f"Fichier : {output.name}")
    print("[OK] Tests d'extraction : 2/2")
    print("=" * 60)


if __name__ == "__main__":
    main()
