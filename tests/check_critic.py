import json
import time

from collections import Counter

from config import RESULTS_DIR

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary
)

from agents.critic import evaluate_content


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def main():

    baseline = (
        RESULTS_DIR
        / "experiments"
        / "generator_final"
    )

    chunks = load_json(
        RESULTS_DIR / "real_course_chunks.json"
    )

    chunk_map = {
        c["chunk_id"]: c for c in chunks
    }

    qcms = [
        GeneratedQCM.model_validate(item)
        for item in load_json(
            baseline / "generated_questions.json"
        )
    ]

    exercises = [
        GeneratedExercise.model_validate(item)
        for item in load_json(
            baseline / "generated_exercises.json"
        )
    ]

    summary = GeneratedSummary.model_validate(
        load_json(
            baseline / "generated_summary.json"
        )
    )

    contents = qcms + exercises + [summary]

    reports = []
    failures = []
    durations = []

    output = RESULTS_DIR / "critic_reports_initial.json"

    criteria_labels = {
        "accuracy": "Exactitude scientifique",
        "alignment": "Alignement avec le cours",
        "completeness": "Completude",
        "explanation": "Qualite du corrige",
        "bloom": "Respect de Bloom",
        "difficulty": "Adaptation de la difficulte"
    }

    print("=" * 65)
    print("       EDUFORGE AI - EVALUATION AGENT CRITIQUE")
    print("=" * 65)

    for index, item in enumerate(contents, 1):

        if isinstance(item, GeneratedSummary):
            content_id = item.summary_id
            kind = "fiche_revision"
        else:
            content_id = item.question_id
            kind = item.question_type

        print(
            f"\n[CRITIQUE] Contenu {index}/{len(contents)}",
            flush=True
        )

        print(f"Identifiant : {content_id}")
        print(f"Type : {kind}")
        print(f"Notion : {item.concept}")
        print(f"Page source : {item.source_number}", flush=True)

        start = time.perf_counter()

        try:
            report = evaluate_content(
                item,
                chunk_map[item.source_id]
            )

        except Exception as error:

            failures.append({
                "content_id": content_id,
                "error": str(error)
            })

            print(f"[ECHEC] {error}", flush=True)
            continue

        duration = time.perf_counter() - start
        durations.append(duration)

        reports.append(report.model_dump())

        print("\n--- SCORES PAR CRITERE ---")

        for criterion, score in (
            report.evaluation.scores.model_dump().items()
        ):
            print(
                f"{criteria_labels[criterion]} : "
                f"{score}/10"
            )

        print(
            f"\nScore global : "
            f"{report.global_score:.2f}/100"
        )

        print(f"Decision : {report.decision}")

        print("\n--- ERREURS DETECTEES ---")

        if not report.evaluation.issues:
            print("Aucune erreur detectee.")

        for number, issue in enumerate(
            report.evaluation.issues, 1
        ):

            print(
                f"\nErreur {number} "
                f"[{issue.severity.upper()}]"
            )

            print(
                f"Critere : "
                f"{criteria_labels[issue.criterion]}"
            )

            print(f"Description : {issue.description}")
            print(f"Correction : {issue.suggestion}")

        print(
            f"\nFeedback : "
            f"{report.evaluation.feedback}"
        )

        print(f"Temps : {duration:.2f} secondes")
        print("[OK] Rapport critique structure")
        print("-" * 65)

        # Sauvegarde progressive
        output.write_text(
            json.dumps(
                reports,
                ensure_ascii=False,
                indent=2
            ),
            encoding="utf-8"
        )

    decisions = Counter(
        report["decision"] for report in reports
    )

    issues = Counter(
        issue["severity"]
        for report in reports
        for issue in report["evaluation"]["issues"]
    )

    print("\n" + "=" * 65)
    print("           BILAN DE L'EVALUATION INITIALE")
    print("=" * 65)

    print(f"Contenus soumis : {len(contents)}")
    print(f"Contenus evalues : {len(reports)}")
    print(f"Echecs techniques : {len(failures)}")

    print(
        f"Acceptes par le critique : "
        f"{decisions['accepted_by_critic']}"
    )

    print(
        f"Contenus a corriger : "
        f"{decisions['needs_revision']}"
    )

    if reports:

        average = sum(
            r["global_score"] for r in reports
        ) / len(reports)

        print(f"Score moyen : {average:.2f}/100")

    print("\n--- GRAVITE DES ERREURS ---")

    for severity in ("mineure", "majeure", "critique"):
        print(f"{severity} : {issues[severity]}")

    print(f"Total des erreurs : {sum(issues.values())}")

    print(
        f"\nTemps des evaluations reussies : "
        f"{sum(durations):.2f} secondes"
    )

    output.write_text(
        json.dumps(
            reports,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    failure_output = (
        RESULTS_DIR / "critic_failures_initial.json"
    )

    failure_output.write_text(
        json.dumps(
            failures,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print(f"Resultats : {output.name}")
    print(f"Echecs : {failure_output.name}")
    print("Validation scientifique finale : NON EFFECTUEE")
    print("=" * 65)

    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
