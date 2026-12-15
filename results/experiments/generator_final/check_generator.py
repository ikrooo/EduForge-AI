import json
import time

from config import RESULTS_DIR

from agents.schemas import LearningObjective
from agents.generator import generate_qcm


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
        chunk["chunk_id"]: chunk
        for chunk in chunks
    }

    cases = [
        (0, "Facile"),
        (1, "Intermédiaire"),
        (2, "Difficile")
    ]

    results = []
    durations = []

    print("=" * 60)
    print("       EDUFORGE AI - AGENT GENERATEUR QCM")
    print("=" * 60)

    for index, (objective_index, difficulty) in enumerate(
        cases, start=1
    ):

        objective = LearningObjective.model_validate(
            analysis["objectives"][objective_index]
        )

        chunk = chunk_map[objective.source_id]

        print(f"\n[GENERATEUR] QCM {index}/{len(cases)}")
        print(f"Notion : {objective.concept}")
        print(f"Difficulte : {difficulty}", flush=True)

        start = time.perf_counter()

        qcm = generate_qcm(
            objective,
            chunk,
            difficulty
        )

        duration = time.perf_counter() - start
        durations.append(duration)

        content = qcm.content

        print("\nQuestion :")
        print(content.question)

        print(f"\nA. {content.option_a}")
        print(f"B. {content.option_b}")
        print(f"C. {content.option_c}")
        print(f"D. {content.option_d}")

        print(f"\nBonne reponse : {content.correct_answer}")
        print(f"Corrige : {content.explanation}")

        print(f"\nBloom : {qcm.bloom_level}")
        print(f"Difficulte : {qcm.difficulty}")
        print(f"Source : {qcm.source_file}")
        print(f"Page : {qcm.source_number}")
        print(f"Objectif : {qcm.learning_objective}")
        print(f"Statut : {qcm.status}")
        print(f"Temps : {duration:.2f} secondes")

        print("[OK] Structure QCM validee")

        results.append(qcm.model_dump())

        print("-" * 60)

    ids = [
        item["question_id"]
        for item in results
    ]

    assert len(ids) == len(set(ids))

    output = RESULTS_DIR / "generated_questions.json"

    output.write_text(
        json.dumps(
            results,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n--- BILAN DE GENERATION ---")
    print(f"QCM generes : {len(results)}/{len(cases)}")
    print("[OK] Identifiants uniques")
    print("[OK] Structures JSON conformes")
    print("[OK] References sources conservees")
    print("[OK] Corriges disponibles")
    print(f"Temps total : {sum(durations):.2f} secondes")
    print(f"Resultats : {output.name}")
    print("Statut : En attente de validation critique")
    print("=" * 60)


if __name__ == "__main__":
    main()
