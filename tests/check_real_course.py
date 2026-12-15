import json

from config import COURSES_DIR, RESULTS_DIR
from tools.document_loader import load_document
from tools.chunker import chunk_document


def main():

    print("=" * 60)
    print("    EDUFORGE AI - VALIDATION SUR UN COURS REEL")
    print("=" * 60)

    path = COURSES_DIR / "cours_reel.pdf"

    document = load_document(path)

    chunks = chunk_document(
        document,
        chunk_size=250,
        overlap=40
    )

    print(f"\nDocument : {document['filename']}")
    print(f"Format   : {document['format']}")
    print(f"Pages avec texte : {document['section_count']}")
    print(f"Nombre de mots   : {document['word_count']}")
    print(f"Nombre de passages : {len(chunks)}")

    assert len(chunks) > 0

    assert all(
        0 < chunk["word_count"] <= 250
        for chunk in chunks
    )

    ids = [chunk["chunk_id"] for chunk in chunks]

    assert len(ids) == len(set(ids))

    print("\n--- APERCU DES TROIS PREMIERS PASSAGES ---")

    for chunk in chunks[:3]:

        print(f"\nID : {chunk['chunk_id']}")
        print(f"Page : {chunk['source_number']}")
        print(f"Mots : {chunk['word_count']}")
        print(f"Texte : {chunk['text'][:200]}...")

    output = RESULTS_DIR / "real_course_chunks.json"

    output.write_text(
        json.dumps(
            chunks,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n" + "-" * 60)
    print("[OK] Extraction du cours reel")
    print("[OK] Decoupage en passages")
    print("[OK] Identifiants uniques")
    print("[OK] References sources conservees")
    print("[OK] Taille des passages respectee")
    print(f"[OK] Resultats : {output.name}")
    print("=" * 60)


if __name__ == "__main__":
    main()
