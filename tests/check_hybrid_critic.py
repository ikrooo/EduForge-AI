import json
import time

from pathlib import Path

from agents.generation_schemas import GeneratedQCM
from agents.hybrid_critic import evaluate_hybrid


def main():

    results = Path("results")

    baseline = (
        results / "experiments" / "generator_final"
    )

    qcms = json.loads(
        (baseline / "generated_questions.json")
        .read_text(encoding="utf-8")
    )

    chunks = json.loads(
        (results / "real_course_chunks.json")
        .read_text(encoding="utf-8")
    )

    chunk_map = {
        c["chunk_id"]: c for c in chunks
    }

    reports = []
    start = time.perf_counter()

    print("=" * 60)
    print("    EDUFORGE AI - AGENT CRITIQUE HYBRIDE")
    print("=" * 60)

    for index in (1, 2):

        item = GeneratedQCM.model_validate(
            qcms[index]
        )

        print(f"\nQCM {index + 1}")
        print(f"Notion : {item.concept}", flush=True)

        review = evaluate_hybrid(
            item,
            chunk_map[item.source_id]
        )

        print("\n--- CONTROLES PYTHON ---")
        print(
            "Anomalies :",
            len(review.deterministic_issues)
        )

        print("\n--- SOLVEUR LLAMA ---")
        print("Statut :", review.solver_result.status)
        print("Reponse :", review.solver_result.answer)
        print(
            "Raisonnement :",
            review.solver_result.reasoning
        )

        print(
            "Comparaison :",
            review.solver_comparison
        )

        print("\n--- CRITIQUE QWEN ---")
        print(
            "Score :",
            review.critic_report.global_score
        )

        print("\n--- ERREURS FUSIONNEES ---")

        if not review.final_issues:
            print("Aucune erreur detectee.")

        for issue in review.final_issues:
            print(f"\n[{issue.severity.upper()}]")
            print("Critere :", issue.criterion)
            print("Description :", issue.description)
            print("Correction :", issue.suggestion)

        print("\n--- DECISION FINALE ---")
        print("Decision :", review.decision)
        print("Verification scientifique requise : OUI")

        reports.append(review.model_dump())

        (results / "hybrid_critic_reports.json").write_text(
            json.dumps(
                reports,
                ensure_ascii=False,
                indent=2
            ),
            encoding="utf-8"
        )

        print("-" * 60)

    assert reports[0]["decision"] == "needs_revision"

    print("\n--- BILAN ---")
    print(f"Contenus examines : {len(reports)}/2")
    print("[OK] Fusion des evaluations")
    print("[OK] QCM incomplet bloque")
    print("[OK] Rapports hybrides sauvegardes")
    print(
        f"Temps total : "
        f"{time.perf_counter() - start:.2f} s"
    )
    print("Resultats : hybrid_critic_reports.json")
    print("=" * 60)


if __name__ == "__main__":
    main()
