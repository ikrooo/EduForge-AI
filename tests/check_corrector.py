import json
import time

from pathlib import Path

from agents.generation_schemas import GeneratedQCM
from agents.critic_schemas import HybridReview
from agents.corrector import correct_content
from tools.content_checks import check_content


def main():

    results = Path("results")

    qcms = json.loads(
        (
            results / "experiments"
            / "generator_final"
            / "generated_questions.json"
        ).read_text(encoding="utf-8")
    )

    chunks = json.loads(
        (results / "real_course_chunks.json")
        .read_text(encoding="utf-8")
    )

    reviews = json.loads(
        (results / "hybrid_critic_reports.json")
        .read_text(encoding="utf-8")
    )

    item = GeneratedQCM.model_validate(qcms[1])

    chunk = next(
        c for c in chunks
        if c["chunk_id"] == item.source_id
    )

    review = HybridReview.model_validate(
        next(
            r for r in reviews
            if r["content_id"] == item.question_id
        )
    )

    print("=" * 60)
    print("    EDUFORGE AI - CORRECTEUR V2")
    print("=" * 60)

    print("\n--- AVANT CORRECTION ---")
    print(item.content.question)

    print("\nErreurs signalees :")

    for issue in review.final_issues:
        print("-", issue.description)

    print(
        "\n[CORRECTEUR] Regeneration guidee...",
        flush=True
    )

    start = time.perf_counter()

    corrected = correct_content(
        item,
        chunk,
        review
    )

    content = corrected.content

    print("\n--- APRES CORRECTION ---")

    print(f"\nQuestion :\n{content.question}")

    print(f"\nA. {content.option_a}")
    print(f"B. {content.option_b}")
    print(f"C. {content.option_c}")
    print(f"D. {content.option_d}")

    print(f"\nBonne reponse : {content.correct_answer}")
    print(f"Corrige : {content.explanation}")

    assert corrected.content != item.content
    assert corrected.question_id == item.question_id
    assert corrected.source_id == item.source_id
    assert corrected.evidence == item.evidence
    assert corrected.learning_objective == item.learning_objective
    assert corrected.bloom_level == item.bloom_level
    assert corrected.difficulty == item.difficulty
    assert corrected.status == "pending_review"

    before = check_content(item)
    after = check_content(corrected)

    assert len(before) == 1
    assert len(after) == 0

    output = results / "corrected_qcm2_v2.json"

    output.write_text(
        json.dumps(
            corrected.model_dump(),
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n--- BILAN ---")
    print("Anomalies avant :", len(before))
    print("Anomalies apres :", len(after))
    print("[OK] Nouveau contenu genere")
    print("[OK] Controle structurel reussi")
    print("[OK] Identifiant conserve")
    print("[OK] Objectif et references conserves")
    print("[OK] Resultat sauvegarde")

    print(
        f"Temps : {time.perf_counter() - start:.2f} s"
    )

    print("Resultats :", output.name)
    print("Reevaluation critique requise : OUI")
    print("=" * 60)


if __name__ == "__main__":
    main()
