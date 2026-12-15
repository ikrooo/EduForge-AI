import json
import time

from pathlib import Path

from agents.generation_schemas import GeneratedQCM
from workflows.reflection import reflection_loop
from tools.content_checks import check_content


def show_qcm(item):

    content = item.content

    print("\nQuestion :")
    print(content.question)

    print(f"\nA. {content.option_a}")
    print(f"B. {content.option_b}")
    print(f"C. {content.option_c}")
    print(f"D. {content.option_d}")

    print(f"\nBonne reponse : {content.correct_answer}")
    print(f"Corrige : {content.explanation}")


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
        chunk["chunk_id"]: chunk
        for chunk in chunks
    }

    item = GeneratedQCM.model_validate(qcms[1])

    print("=" * 65)
    print("       EDUFORGE AI - REFLECTION LOOP")
    print("=" * 65)

    print("\n--- CONTENU INITIAL ---")

    show_qcm(item)

    print(
        "\nAnomalies structurelles :",
        len(check_content(item))
    )

    start = time.perf_counter()

    result = reflection_loop(
        item,
        chunk_map[item.source_id],
        max_corrections=2
    )

    duration = time.perf_counter() - start

    output = results / "reflection_qcm2.json"

    output.write_text(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    final_item = GeneratedQCM.model_validate(
        result["final_content"]
    )

    print("\n" + "=" * 65)
    print("             CONTENU FINAL")
    print("=" * 65)

    show_qcm(final_item)

    print("\n--- COMPARAISON AVANT / APRES ---")

    for version in result["history"]:

        review = version["review"]

        print(f"\nIteration {version['iteration']}")

        if review is None:
            print("Evaluation non disponible.")
            print(version.get("error", ""))
            continue

        print(
            "Score :",
            review["critic_report"]["global_score"]
        )

        print("Decision :", review["decision"])

        print(
            "Signalements :",
            len(review["final_issues"])
        )

    assert final_item.question_id == item.question_id
    assert final_item.source_id == item.source_id
    assert final_item.evidence == item.evidence
    assert final_item.bloom_level == item.bloom_level
    assert final_item.difficulty == item.difficulty
    assert final_item.status == "pending_review"

    assert result["corrections"] <= 2

    print("\n--- BILAN FINAL ---")

    print(
        "Anomalies structurelles avant :",
        len(check_content(item))
    )

    print(
        "Anomalies structurelles apres :",
        len(check_content(final_item))
    )

    print("Evaluations :", result["evaluations"])
    print("Corrections :", result["corrections"])
    print("Statut :", result["status"])
    print("Arret :", result["stop_reason"])

    print("[OK] Identifiant conserve")
    print("[OK] References sources conservees")
    print("[OK] Historique sauvegarde")
    print("[OK] Limite de corrections respectee")

    print(f"Temps total : {duration:.2f} secondes")
    print(f"Resultats : {output.name}")

    print(
        "Validation scientifique requise : OUI"
    )

    print("=" * 65)


if __name__ == "__main__":
    main()
