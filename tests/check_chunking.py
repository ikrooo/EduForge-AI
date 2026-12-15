import json

from config import COURSES_DIR, RESULTS_DIR
from tools.document_loader import load_document
from tools.chunker import chunk_document


def main():

    print("=" * 60)
    print("       EDUFORGE AI - DOCUMENT CHUNKING")
    print("=" * 60)

    all_chunks = []

    files = [
        "cours_test_python.pdf",
        "cours_test_ia.pptx"
    ]

    for filename in files:

        document = load_document(
            COURSES_DIR / filename
        )

        chunks = chunk_document(
            document,
            chunk_size=250,
            overlap=40
        )

        print(f"\nDocument : {filename}")
        print(f"Sections : {document['section_count']}")
        print(f"Passages : {len(chunks)}")

        for chunk in chunks:
            print(
                f"\n[PASSAGE] {chunk['chunk_id']}"
            )
            print(
                f"Reference : {chunk['source_type']} "
                f"{chunk['source_number']}"
            )
            print(f"Mots : {chunk['word_count']}")
            print(f"Texte : {chunk['text'][:100]}...")

        all_chunks.extend(chunks)

    output = RESULTS_DIR / "document_chunks.json"

    output.write_text(
        json.dumps(
            all_chunks,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n" + "-" * 60)
    print(f"[OK] Total : {len(all_chunks)} passages")
    print("[OK] References sources conservees")
    print(f"[OK] Resultats : {output.name}")
    print("=" * 60)


if __name__ == "__main__":
    main()
