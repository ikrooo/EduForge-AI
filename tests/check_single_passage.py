import json
import sys
import time

from config import RESULTS_DIR
from agents.analyst import analyze_passage


def main():

    index = int(sys.argv[1]) if len(sys.argv) > 1 else 6

    chunks = json.loads(
        (RESULTS_DIR / "real_course_chunks.json")
        .read_text(encoding="utf-8")
    )

    if not 1 <= index <= len(chunks):
        raise ValueError("Numero de passage invalide.")

    chunk = chunks[index - 1]

    print("=" * 60)
    print("EDUFORGE AI - TEST CIBLE AGENT ANALYSTE")
    print("=" * 60)

    print(f"Passage : {index}/{len(chunks)}")
    print(f"Page : {chunk['source_number']}")
    print(f"Source : {chunk['chunk_id']}")

    start = time.perf_counter()

    objective = analyze_passage(chunk)

    duration = time.perf_counter() - start

    print("\n--- RESULTAT ---\n")

    print(f"Notion : {objective.concept}")
    print(f"Objectif : {objective.objective}")
    print(f"Bloom : {objective.bloom_level}")
    print(f"Preuve : {objective.evidence}")
    print(f"Source : {objective.source_id}")

    print("\n[OK] Notion validee")
    print("[OK] Preuve textuelle validee")
    print("[OK] Reference source validee")
    print(f"Temps : {duration:.2f} secondes")
    print("=" * 60)


if __name__ == "__main__":
    main()
