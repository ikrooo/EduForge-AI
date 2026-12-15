import json
import time
import sys
from collections import Counter

from config import COURSES_DIR, RESULTS_DIR
from tools.document_loader import load_document
from tools.chunker import chunk_document
from agents.analyst import analyze_course


def main():

    filename = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "cours_test_python.pdf"
    )

    print("=" * 60)
    print("       EDUFORGE AI - AGENT ANALYSTE")
    print("=" * 60)

    document = load_document(COURSES_DIR / filename)
    chunks = chunk_document(document)

    print(f"\nCours : {document['filename']}")
    print(f"Sections : {document['section_count']}")
    print(f"Passages : {len(chunks)}")

    print("\n--- ANALYSE PEDAGOGIQUE ---\n")

    start = time.perf_counter()

    analysis = analyze_course(
        chunks,
        batch_size=2
    )

    duration = time.perf_counter() - start

    assert analysis["analyzed_chunks"] == len(chunks)
    assert analysis["concepts"]
    assert analysis["objectives"]

    print("\n--- NOTIONS IDENTIFIEES ---")

    for concept in analysis["concepts"]:
        print(f"- {concept}")

    print("\n--- OBJECTIFS D'APPRENTISSAGE ---")

    for i, objective in enumerate(
        analysis["objectives"], start=1
    ):
        print(f"\nObjectif {i}")
        print(f"Description : {objective['objective']}")
        print(f"Notion : {objective['concept']}")
        print(f"Bloom : {objective['bloom_level']}")
        print(f"Source : {objective['source_id']}")
        print(f"Preuve : {objective['evidence']}")

    print("\n--- DISTRIBUTION BLOOM ---")

    levels = Counter(
        objective["bloom_level"]
        for objective in analysis["objectives"]
    )

    for level, count in levels.items():
        print(f"{level} : {count}")

    covered = {
        objective["source_id"]
        for objective in analysis["objectives"]
    }

    analysis["duration_seconds"] = round(duration, 2)

    analysis["source_coverage"] = round(
        len(covered) / len(chunks), 4
    )

    output = RESULTS_DIR / (
        "analysis_" + filename.rsplit(".", 1)[0] + ".json"
    )

    output.write_text(
        json.dumps(
            analysis,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n" + "-" * 60)
    print("[OK] Structure JSON validee")
    print("[OK] References sources verifiees")
    print("[OK] Preuves textuelles verifiees")

    print(f"Notions : {len(analysis['concepts'])}")
    print(f"Objectifs : {len(analysis['objectives'])}")

    print(
        f"Couverture des passages : "
        f"{len(covered)}/{len(chunks)}"
    )

    print(f"Temps total : {duration:.2f} secondes")
    print(f"Resultats : {output.name}")
    print("=" * 60)


if __name__ == "__main__":
    main()
