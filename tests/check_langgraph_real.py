import json
import time

from pathlib import Path

from workflows.graph import run_workflow


OUTPUT = Path("results/langgraph_real_workflow.json")


def serialize(value):

    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")

    raise TypeError(
        f"Type non serialisable : {type(value).__name__}"
    )


def main():

    print("=" * 65)
    print("      EDUFORGE AI - WORKFLOW LANGGRAPH REEL")
    print("=" * 65)

    print("Document : cours_reel.pdf")
    print("Type : QCM")
    print("Difficulte : Intermediaire")
    print("Objectif : index 1")
    print("Corrections maximales : 2")
    print("Simulation des agents : NON")

    print("\n--- EXECUTION MULTI-AGENTS ---\n")

    start = time.perf_counter()

    result = run_workflow(
        document_path="data/courses/cours_reel.pdf",
        content_type="qcm",
        difficulty="Intermédiaire",
        objective_index=1,
        max_corrections=2
    )

    duration = time.perf_counter() - start

    # Sauvegarde complete du resultat

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT.write_text(
        json.dumps(
            {
                "duration_seconds": round(duration, 2),
                "simulation": False,
                "workflow": result
            },
            default=serialize,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n" + "=" * 65)
    print("           ANALYSE PEDAGOGIQUE")
    print("=" * 65)

    print(
        "Sections :",
        len(result.get("sections", []))
    )

    print(
        "Passages :",
        len(result.get("chunks", []))
    )

    print(
        "Objectifs :",
        len(result.get("objectives", []))
    )

    objective = result.get("selected_objective")

    if objective is not None:

        print("Notion :", objective.concept)
        print("Objectif :", objective.objective)
        print("Bloom :", objective.bloom_level)
        print("Source :", objective.source_id)
        print("Evidence :", objective.evidence)

    print("\n" + "=" * 65)
    print("           CONTENU INITIAL")
    print("=" * 65)

    initial = result.get("initial_content")

    if initial is not None:

        print(json.dumps(
            initial.content.model_dump(),
            ensure_ascii=False,
            indent=2
        ))

    else:

        print("Aucun contenu initial disponible.")

    print("\n" + "=" * 65)
    print("           HISTORIQUE DES EVALUATIONS")
    print("=" * 65)

    for version in result.get("history", []):

        review = version["review"]

        report = review["critic_report"]

        print(
            "\nIteration :",
            version["iteration"]
        )

        print(
            "Score :",
            report["global_score"],
            "/100"
        )

        print(
            "Decision :",
            review["decision"]
        )

        issues = review.get("final_issues", [])

        print("Signalements :", len(issues))

        for issue in issues:

            print(
                "-",
                issue["severity"],
                ":",
                issue["description"]
            )

    print("\n" + "=" * 65)
    print("              CONTENU FINAL")
    print("=" * 65)

    final = result.get("current_content")

    if final is not None:

        content = final.content

        print("\nQuestion :")
        print(content.question)

        for letter in "abcd":

            print(
                letter.upper() + ".",
                getattr(content, "option_" + letter)
            )

        print(
            "\nBonne reponse :",
            content.correct_answer
        )

        print("Corrige :", content.explanation)

    else:

        print("Aucun contenu final disponible.")

    print("\n" + "=" * 65)
    print("           HISTORIQUE DES EVENEMENTS")
    print("=" * 65)

    for index, event in enumerate(
        result.get("events", []), 1
    ):

        print(
            f"{index}.",
            event["agent"],
            ":",
            event["message"]
        )

    print("\n" + "=" * 65)
    print("               BILAN FINAL")
    print("=" * 65)

    print("Statut :", result["status"])
    print("Raison d'arret :", result["stop_reason"])
    print("Evaluations :", result["evaluations"])
    print("Corrections :", result["corrections"])
    print("Erreur :", result.get("error"))
    print(f"Temps total : {duration:.2f} s")

    assert result["corrections"] <= 2

    assert result["evaluations"] <= 3

    assert result["current_step"] == "finalize"

    assert result["final_verification_required"] is True

    if initial is not None and final is not None:

        assert initial.model_dump(
            exclude={"content"}
        ) == final.model_dump(
            exclude={"content"}
        )

        print("[OK] Metadonnees conservees")

    print("[OK] Limite de corrections respectee")
    print("[OK] Limite d'evaluations respectee")
    print("[OK] Finalisation automatique")
    print("[OK] Historique sauvegarde")

    if result["status"] == "failed":

        print("[ECHEC] Workflow interrompu")

    elif result["status"] == "requires_human_review":

        print("[ATTENTION] Revision humaine necessaire")

    else:

        print("[OK] Contenu accepte par le critique")

    print("Validation scientifique finale : NON")
    print("Resultats :", OUTPUT)

    print("=" * 65)


if __name__ == "__main__":
    main()
