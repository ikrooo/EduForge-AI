import json
import time

from pathlib import Path

from agents.generation_schemas import (
    GeneratedExercise,
    GeneratedSummary
)

from agents.critic_schemas import (
    CriticReport,
    CriticContent,
    HybridReview
)

from agents.critic import decide
from agents.corrector import correct_content
from tools.content_checks import check_content


RESULTS = Path("results")

BASELINE = (
    RESULTS / "experiments" / "generator_final"
)


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def build_guided_review(item, issue):

    content_id = getattr(
        item,
        "question_id",
        getattr(item, "summary_id", None)
    )

    scores = {
        "accuracy": 9,
        "alignment": 9,
        "completeness": 9,
        "explanation": 9,
        "bloom": 9,
        "difficulty": 9
    }

    scores[issue["criterion"]] = 6

    evaluation = CriticContent.model_validate({
        "scores": scores,
        "issues": [issue],
        "feedback": (
            "Correction guidee par une observation humaine."
        )
    })

    report = CriticReport(
        review_id="HUMAN-GUIDED-" + content_id,
        content_id=content_id,
        evaluation=evaluation,
        global_score=evaluation.scores.weighted_score(),
        decision=decide(evaluation),
        source_id=item.source_id,
        iteration=1
    )

    return HybridReview(
        content_id=content_id,
        critic_report=report,
        solver_result=None,
        solver_comparison="not_applicable",
        deterministic_issues=[],
        final_issues=evaluation.issues,
        decision="needs_revision"
    )


def main():

    exercises = [
        GeneratedExercise.model_validate(data)
        for data in load_json(
            BASELINE / "generated_exercises.json"
        )
    ]

    summary = GeneratedSummary.model_validate(
        load_json(
            BASELINE / "generated_summary.json"
        )
    )

    chunks = load_json(
        RESULTS / "real_course_chunks.json"
    )

    chunk_map = {
        c["chunk_id"]: c for c in chunks
    }

    cases = [
        (
            exercises[0],
            {
                "criterion": "completeness",
                "severity": "majeure",
                "description": (
                    "La reponse attendue ne traite pas "
                    "toutes les demandes de l'enonce."
                ),
                "suggestion": (
                    "Fournir une reponse complete "
                    "pour chaque demande."
                )
            }
        ),
        (
            exercises[1],
            {
                "criterion": "alignment",
                "severity": "majeure",
                "description": (
                    "L'exercice reproduit presque "
                    "exactement un exercice du cours."
                ),
                "suggestion": (
                    "Creer un nouvel exercice equivalent "
                    "avec des valeurs differentes et "
                    "recalculer le resultat attendu."
                )
            }
        ),
        (
            summary,
            {
                "criterion": "accuracy",
                "severity": "majeure",
                "description": (
                    "La fiche laisse entendre que "
                    "l'instruction else est obligatoire."
                ),
                "suggestion": (
                    "Expliquer que else est facultatif "
                    "en Python."
                )
            }
        )
    ]

    reports = []
    start = time.perf_counter()

    output = (
        RESULTS / "corrector_multicontent.json"
    )

    print("=" * 65)
    print("   EDUFORGE AI - CORRECTEUR MULTICONTENU")
    print("=" * 65)

    print("Feedback : observations humaines")
    print("Evaluation autonome du critique : NON")

    for index, (item, issue) in enumerate(cases, 1):

        kind = getattr(
            item,
            "question_type",
            "fiche_revision"
        )

        print(f"\n--- CONTENU {index}/3 ---")
        print("Type :", kind)
        print("Notion :", item.concept)
        print("Probleme :", issue["description"])
        print("Correction demandee :", issue["suggestion"])

        print("\n--- AVANT ---")

        print(json.dumps(
            item.content.model_dump(),
            ensure_ascii=False,
            indent=2
        ))

        review = build_guided_review(item, issue)

        print(
            "\n[CORRECTEUR] Regeneration...",
            flush=True
        )

        entry = {
            "type": kind,
            "feedback_origin": "human",
            "initial": item.model_dump()
        }

        try:

            corrected = correct_content(
                item,
                chunk_map[item.source_id],
                review
            )

            assert corrected.content != item.content

            assert corrected.model_dump(
                exclude={"content"}
            ) == item.model_dump(
                exclude={"content"}
            )

            assert not any(
                issue.severity in ("majeure", "critique")
                for issue in check_content(corrected)
            )

            print("\n--- APRES ---")

            print(json.dumps(
                corrected.content.model_dump(),
                ensure_ascii=False,
                indent=2
            ))

            entry["corrected"] = corrected.model_dump()
            entry["status"] = "regenerated"

            print("[OK] Nouveau contenu genere")
            print("[OK] Metadonnees conservees")
            print("[OK] Structure validee")
            print("Validation scientifique : EN ATTENTE")

        except Exception as error:

            entry["status"] = "failed"
            entry["error"] = str(error)

            print("[ECHEC]", error)

        reports.append(entry)

        output.write_text(
            json.dumps(
                reports,
                ensure_ascii=False,
                indent=2
            ),
            encoding="utf-8"
        )

        print("-" * 65)

    successful = sum(
        item["status"] == "regenerated"
        for item in reports
    )

    print("\n--- BILAN FINAL ---")
    print("Contenus soumis :", len(cases))
    print("Contenus regeneres :", successful)
    print("Echecs :", len(cases) - successful)

    print(
        f"Temps total : "
        f"{time.perf_counter() - start:.2f} s"
    )

    print("Resultats :", output.name)
    print("Feedback humain : OUI")
    print("Validation scientifique finale : NON")
    print("=" * 65)


if __name__ == "__main__":
    main()
