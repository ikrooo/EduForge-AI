import json
import time

from pathlib import Path
from collections import Counter

from agents.generation_schemas import GeneratedQCM

from agents.solver import (
    solve_qcm,
    compare_answers,
    SOLVER_MODEL
)


def main():

    results = Path("results")

    qcms = json.loads(
        (results / "generated_questions.json")
        .read_text(encoding="utf-8")
    )

    reports = []
    start = time.perf_counter()

    print("=" * 60)
    print("    EDUFORGE AI - RESOLUTION A L'AVEUGLE")
    print("=" * 60)

    print("Generateur : qwen2.5:3b")
    print(f"Solveur : {SOLVER_MODEL}")
    print("Corrige masque : OUI")

    for index, data in enumerate(qcms, 1):

        item = GeneratedQCM.model_validate(data)

        print(f"\nQCM {index}/{len(qcms)}")
        print(f"Notion : {item.concept}")
        print(
            f"Question : {item.content.question}",
            flush=True
        )

        result = solve_qcm(item)

        comparison = compare_answers(
            item, result
        )

        print("\n--- RESOLUTION INDEPENDANTE ---")
        print(f"Statut : {result.status}")
        print(f"Reponse solveur : {result.answer}")
        print(f"Raisonnement : {result.reasoning}")

        print("\n--- COMPARAISON ---")

        print(
            "Reponse generateur :",
            item.content.correct_answer
        )

        print(f"Resultat : {comparison}")

        reports.append({
            "content_id": item.question_id,
            "solver_model": SOLVER_MODEL,
            "solver_result": result.model_dump(),
            "generator_answer": (
                item.content.correct_answer
            ),
            "comparison": comparison
        })

        (results / "solver_reports.json").write_text(
            json.dumps(
                reports,
                ensure_ascii=False,
                indent=2
            ),
            encoding="utf-8"
        )

        print("-" * 60)

    print("\n--- BILAN ---")
    print(f"QCM resolus ou examines : {len(reports)}")

    for key, count in Counter(
        r["comparison"] for r in reports
    ).items():
        print(f"{key} : {count}")

    print(
        f"Temps total : "
        f"{time.perf_counter() - start:.2f} s"
    )

    print("Resultats : solver_reports.json")
    print("Validation scientifique finale : NON")
    print("=" * 60)


if __name__ == "__main__":
    main()
