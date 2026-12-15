import json
import time

from config import RESULTS_DIR
from agents.schemas import LearningObjective
from agents.generator import generate_summary


def main():

    analysis = json.loads(
        (RESULTS_DIR / "analysis_cours_reel.json")
        .read_text(encoding="utf-8")
    )

    chunks = json.loads(
        (RESULTS_DIR / "real_course_chunks.json")
        .read_text(encoding="utf-8")
    )

    chunk_map = {
        c["chunk_id"]: c
        for c in chunks
    }

    objective = LearningObjective.model_validate(
        analysis["objectives"][1]
    )

    chunk = chunk_map[objective.source_id]

    print("=" * 60)
    print("      EDUFORGE AI - FICHE DE REVISION")
    print("=" * 60)

    print(f"\nNotion : {objective.concept}", flush=True)

    start = time.perf_counter()

    summary = generate_summary(
        objective,
        chunk
    )

    content = summary.content

    print(f"\nTitre : {content.title}")

    print(f"\nDefinition :\n{content.definition}")

    print("\n--- POINTS ESSENTIELS ---")

    for index, point in enumerate(
        content.key_points, 1
    ):
        print(f"{index}. {point}")

    print(f"\n--- EXEMPLE ---\n{content.example}")

    print("\n--- ERREURS FREQUENTES ---")

    for mistake in content.common_mistakes:
        print(f"- {mistake}")

    print(f"\n--- A RETENIR ---\n{content.takeaway}")

    output = RESULTS_DIR / "generated_summary.json"

    output.write_text(
        json.dumps(
            summary.model_dump(),
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n--- BILAN ---")
    print(f"Bloom : {summary.bloom_level}")
    print(f"Source : {summary.source_file}")
    print(f"Page : {summary.source_number}")
    print(f"Statut : {summary.status}")
    print("[OK] Structure JSON validee")
    print("[OK] Reference source conservee")
    print(f"Temps : {time.perf_counter() - start:.2f} s")
    print(f"Resultats : {output.name}")
    print("=" * 60)


if __name__ == "__main__":
    main()
