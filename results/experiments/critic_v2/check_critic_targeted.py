import json
import time
from pathlib import Path

from agents.critic import evaluate_content
from agents.generation_schemas import GeneratedQCM
from tools.content_checks import check_content


def main():

    results = Path("results")

    qcms = json.loads(
        (results / "generated_questions.json")
        .read_text(encoding="utf-8")
    )

    chunks = json.loads(
        (results / "real_course_chunks.json")
        .read_text(encoding="utf-8")
    )

    chunk_map = {
        chunk["chunk_id"]: chunk
        for chunk in chunks
    }

    reports = []

    print("=" * 60)
    print("    EDUFORGE AI - TEST CIBLE CRITIQUE V2")
    print("=" * 60)

    for index in (1, 2):

        qcm = GeneratedQCM.model_validate(qcms[index])

        print(f"\nQCM {index + 1}")
        print(f"Notion : {qcm.concept}")
        print(f"Question : {qcm.content.question}")

        print(
            "Anomalies Python :",
            len(check_content(qcm)),
            flush=True
        )

        start = time.perf_counter()

        report = evaluate_content(
            qcm,
            chunk_map[qcm.source_id]
        )

        print("\n--- EVALUATION V2 ---")

        for criterion, score in (
            report.evaluation.scores.model_dump().items()
        ):
            print(f"{criterion} : {score}/10")

        print(f"\nScore V1 : 100/100")
        print(f"Score V2 : {report.global_score}/100")
        print(f"Decision : {report.decision}")

        print("\n--- ERREURS DETECTEES ---")

        for issue in report.evaluation.issues:

            print(f"\n[{issue.severity.upper()}]")
            print(f"Critere : {issue.criterion}")
            print(f"Description : {issue.description}")
            print(f"Correction : {issue.suggestion}")

        if not report.evaluation.issues:
            print("Aucune erreur detectee.")

        print(f"\nFeedback : {report.evaluation.feedback}")

        print(
            f"Temps : "
            f"{time.perf_counter() - start:.2f} s"
        )

        reports.append(report.model_dump())

        (results / "critic_reports_v2_targeted.json").write_text(
            json.dumps(
                reports,
                ensure_ascii=False,
                indent=2
            ),
            encoding="utf-8"
        )

        print("-" * 60)

    assert reports[0]["decision"] == "needs_revision"

    print("\n[OK] QCM incomplet bloque")
    print("[OK] Resultats V2 sauvegardes")
    print("=" * 60)


if __name__ == "__main__":
    main()
