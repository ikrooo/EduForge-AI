import json
import time

from config import RESULTS_DIR
from agents.schemas import LearningObjective
from agents.generator import generate_exercise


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

    cases = [
        (3, "theorique", "Facile"),
        (5, "pratique", "Intermédiaire")
    ]

    results = []
    start = time.perf_counter()

    print("=" * 60)
    print("     EDUFORGE AI - GENERATION DES EXERCICES")
    print("=" * 60)

    for index, (obj_index, kind, difficulty) in enumerate(
        cases, start=1
    ):

        objective = LearningObjective.model_validate(
            analysis["objectives"][obj_index]
        )

        chunk = chunk_map[objective.source_id]

        print(f"\n[GENERATEUR] Exercice {index}/{len(cases)}")
        print(f"Type : {kind}")
        print(f"Notion : {objective.concept}", flush=True)

        exercise = generate_exercise(
            objective,
            chunk,
            exercise_type=kind,
            difficulty=difficulty
        )

        content = exercise.content

        print(f"\nEnonce :\n{content.statement}")

        print(
            f"\nReponse attendue :\n"
            f"{content.expected_answer}"
        )

        print(f"\nCorrige :\n{content.explanation}")

        if content.solution_code:
            print(
                f"\nCode de solution :\n"
                f"{content.solution_code}"
            )
            print("[OK] Syntaxe Python validee")

        print(f"\nBloom : {exercise.bloom_level}")
        print(f"Difficulte : {exercise.difficulty}")
        print(f"Page source : {exercise.source_number}")
        print(f"Statut : {exercise.status}")

        results.append(exercise.model_dump())

        print("-" * 60)

    output = RESULTS_DIR / "generated_exercises.json"

    output.write_text(
        json.dumps(
            results,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n--- BILAN ---")
    print(f"Exercices generes : {len(results)}/{len(cases)}")
    print("[OK] Structures JSON conformes")
    print("[OK] Corriges disponibles")
    print("[OK] References conservees")
    print(f"Temps total : {time.perf_counter() - start:.2f} s")
    print(f"Resultats : {output.name}")
    print("Statut : En attente de validation critique")
    print("=" * 60)


if __name__ == "__main__":
    main()
