import json
from pathlib import Path

import dspy

from optimization.dataset import (
    load_split,
    validate_splits
)
from optimization.lm_config import create_lm, MODEL_NAME
from optimization.programs import build_program
from optimization.evaluator import evaluate_program


OUTPUT_DIR = Path("results/dspy")


def main():

    splits = {
        name: load_split(name)
        for name in ("train", "validation", "test")
    }

    validate_splits(splits)

    test_ids = [
        row["id"] for row in splits["test"]
    ]

    optimized_path = OUTPUT_DIR / "optimized_direct.json"

    if not optimized_path.is_file():
        raise FileNotFoundError(str(optimized_path))

    lm = create_lm(
        temperature=0.0,
        max_tokens=512
    )

    dspy.configure(lm=lm)

    baseline_program = build_program("direct")

    optimized_program = build_program("direct")
    optimized_program.load(str(optimized_path))

    train_questions = {
        (row["domain"], row["passage"], row["question"])
        for row in splits["train"]
    }

    demo_count = 0

    for _, predictor in optimized_program.named_predictors():

        for demo in predictor.demos:

            if isinstance(demo, dict):
                key = (
                    demo["domain"],
                    demo["passage"],
                    demo["question"]
                )
            else:
                key = (
                    demo.domain,
                    demo.passage,
                    demo.question
                )

            if key not in train_questions:
                raise ValueError(
                    "Demonstration hors entrainement."
                )

            demo_count += 1

    assert demo_count == 4

    print("=== EVALUATION FINALE DSPY ===")
    print("Modele :", MODEL_NAME)
    print("Temperature : 0.0")
    print("Ensemble : test")
    print("Exemples :", len(test_ids))
    print("Demonstrations optimisees :", demo_count)
    print("[OK] Demonstrations issues du train")
    print("[OK] Ensembles sans chevauchement")

    baseline = evaluate_program(
        program=baseline_program,
        strategy="test_baseline",
        split="test",
        output_path=OUTPUT_DIR / "test_baseline.json"
    )

    optimized = evaluate_program(
        program=optimized_program,
        strategy="test_optimized",
        split="test",
        output_path=OUTPUT_DIR / "test_optimized.json"
    )

    for report in (baseline, optimized):

        assert report["complete"] is True

        assert [
            row["id"] for row in report["records"]
        ] == test_ids

    before = baseline["summary"]
    after = optimized["summary"]

    gain = round(
        after["accuracy_percent"]
        - before["accuracy_percent"],
        2
    )

    transitions = {
        "improved": 0,
        "regressed": 0,
        "unchanged_correct": 0,
        "unchanged_incorrect": 0
    }

    for old, new in zip(
        baseline["records"],
        optimized["records"]
    ):

        assert old["id"] == new["id"]

        if new["score"] > old["score"]:
            transitions["improved"] += 1

        elif new["score"] < old["score"]:
            transitions["regressed"] += 1

        elif new["score"] == 1.0:
            transitions["unchanged_correct"] += 1

        else:
            transitions["unchanged_incorrect"] += 1

    comparison = {
        "model": MODEL_NAME,
        "split": "test",
        "temperature": 0.0,
        "max_tokens": 512,
        "cache": False,
        "demonstrations": demo_count,
        "same_examples": True,
        "before": before,
        "after": after,
        "gain_percentage_points": gain,
        "transitions": transitions,
        "technical_errors": (
            before["errors"] + after["errors"]
        )
    }

    destination = OUTPUT_DIR / "final_test_comparison.json"

    destination.write_text(
        json.dumps(
            comparison,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n=== RESULTATS FINAUX SUR TEST ===")

    print(
        f"Avant : {before['correct']}/{before['total']} "
        f"({before['accuracy_percent']} %)"
    )

    print(
        f"Apres : {after['correct']}/{after['total']} "
        f"({after['accuracy_percent']} %)"
    )

    print(f"Gain : {gain:+.2f} points")

    print(
        "Duree avant :",
        before["total_duration_seconds"],
        "s"
    )

    print(
        "Duree apres :",
        after["total_duration_seconds"],
        "s"
    )

    print("\n=== RESULTATS PAR DOMAINE ===")

    for domain in sorted(before["by_domain"]):

        old = before["by_domain"][domain]
        new = after["by_domain"][domain]

        print(
            f"{domain:25s} : "
            f"{old['accuracy_percent']:6.1f} % "
            f"-> {new['accuracy_percent']:6.1f} %"
        )

    print("\n=== TRANSITIONS ===")

    for name, count in transitions.items():
        print(f"{name:25s} : {count}")

    print(
        "\nErreurs techniques :",
        comparison["technical_errors"]
    )

    print("\nRapport :", destination)


if __name__ == "__main__":
    main()
