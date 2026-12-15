import json
from pathlib import Path

import dspy

from optimization.lm_config import create_lm, MODEL_NAME
from optimization.programs import build_program
from optimization.evaluator import evaluate_program
from optimization.dataset import load_split


OUTPUT_DIR = Path("results/dspy")


def load_json(path):

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def main():

    baseline_path = OUTPUT_DIR / "baseline_direct.json"
    optimized_path = OUTPUT_DIR / "optimized_direct.json"

    for path in (baseline_path, optimized_path):

        if not path.is_file():
            raise FileNotFoundError(str(path))

    baseline = load_json(baseline_path)

    validation_ids = [
        row["id"]
        for row in load_split("validation")
    ]

    baseline_ids = [
        row["id"]
        for row in baseline["records"]
    ]

    assert baseline["complete"] is True
    assert baseline["split"] == "validation"
    assert baseline_ids == validation_ids
    assert baseline["summary"]["errors"] == 0

    lm = create_lm(
        temperature=0.0,
        max_tokens=512
    )

    dspy.configure(lm=lm)

    program = build_program("direct")
    program.load(str(optimized_path))

    print("=== EVALUATION APRES OPTIMISATION ===")
    print("Modele :", MODEL_NAME)
    print("Strategie : Predict + BootstrapFewShot")
    print("Temperature : 0.0")
    print("Ensemble : validation")
    print("Nombre d'exemples :", len(validation_ids))
    print("Cache : desactive")

    optimized = evaluate_program(
        program=program,
        strategy="optimized_direct",
        split="validation",
        output_path=(
            OUTPUT_DIR / "optimized_validation.json"
        )
    )

    optimized_ids = [
        row["id"]
        for row in optimized["records"]
    ]

    assert optimized["complete"] is True
    assert optimized_ids == baseline_ids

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

        previous = old["score"]
        current = new["score"]

        if current > previous:
            transitions["improved"] += 1

        elif current < previous:
            transitions["regressed"] += 1

        elif current == 1.0:
            transitions["unchanged_correct"] += 1

        else:
            transitions["unchanged_incorrect"] += 1

    comparison = {
        "model": MODEL_NAME,
        "split": "validation",
        "before": before,
        "after": after,
        "gain_percentage_points": gain,
        "transitions": transitions,
        "same_examples": True,
        "technical_errors": after["errors"],
        "test_used": False
    }

    destination = (
        OUTPUT_DIR / "before_after_validation.json"
    )

    destination.write_text(
        json.dumps(
            comparison,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n=== COMPARAISON AVANT / APRES ===")

    print(
        f"Avant optimisation : "
        f"{before['correct']}/{before['total']} "
        f"({before['accuracy_percent']} %)"
    )

    print(
        f"Apres optimisation : "
        f"{after['correct']}/{after['total']} "
        f"({after['accuracy_percent']} %)"
    )

    print(f"Gain : {gain:+.2f} points")

    print(
        f"Duree avant : "
        f"{before['total_duration_seconds']} s"
    )

    print(
        f"Duree apres : "
        f"{after['total_duration_seconds']} s"
    )

    print("\n=== TRANSITIONS ===")

    for name, count in transitions.items():
        print(f"{name:25s} : {count}")

    print("\n=== RESULTATS PAR DOMAINE ===")

    for domain in sorted(before["by_domain"]):

        old = before["by_domain"][domain]
        new = after["by_domain"][domain]

        print(
            f"{domain:25s} : "
            f"{old['accuracy_percent']:6.1f} % "
            f"-> {new['accuracy_percent']:6.1f} %"
        )

    print("\n=== CONCLUSION ===")

    if after["errors"]:

        print(
            "[ATTENTION] Erreurs techniques detectees."
        )

    elif gain > 0:

        print("[OK] Amelioration mesuree.")

    elif gain == 0:

        print("[INFO] Exactitude inchangee.")

    else:

        print("[INFO] Regression mesuree.")

    print("Rapport :", destination)


if __name__ == "__main__":
    main()
