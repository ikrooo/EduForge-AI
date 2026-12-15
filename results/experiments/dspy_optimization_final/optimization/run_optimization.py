import json
import time
from pathlib import Path

import dspy

from optimization.lm_config import create_lm, MODEL_NAME
from optimization.programs import build_program
from optimization.examples import load_dspy_examples
from optimization.metrics import pedagogical_metric


def main():

    output_dir = Path("results/dspy")
    output_dir.mkdir(parents=True, exist_ok=True)

    trainset = load_dspy_examples("train")

    if len(trainset) != 30:
        raise ValueError("Dataset d'entrainement incomplet.")

    lm = create_lm(
        temperature=0.0,
        max_tokens=512
    )

    dspy.configure(lm=lm)

    student = build_program("direct")

    optimizer = dspy.BootstrapFewShot(
        metric=pedagogical_metric,
        metric_threshold=1.0,
        max_bootstrapped_demos=4,
        max_labeled_demos=4,
        max_rounds=1
    )

    print("=== OPTIMISATION DSPY ===")
    print("Modele :", MODEL_NAME)
    print("Programme : Predict")
    print("Optimiseur : BootstrapFewShot")
    print("Ensemble : train")
    print("Exemples disponibles :", len(trainset))
    print("Temperature : 0.0")
    print("Test utilise : non")
    print("\nOptimisation en cours...", flush=True)

    started = time.perf_counter()

    optimized = optimizer.compile(
        student,
        trainset=trainset
    )

    duration = round(
        time.perf_counter() - started,
        2
    )

    destination = output_dir / "optimized_direct.json"

    optimized.save(str(destination))

    if not destination.is_file():
        raise FileNotFoundError(
            "Programme optimise non sauvegarde."
        )

    restored = build_program("direct")
    restored.load(str(destination))

    predictors = []

    for name, predictor in optimized.named_predictors():

        demos = list(predictor.demos)

        predictors.append({
            "name": name,
            "demonstrations": len(demos)
        })

        print(f"\nPredicteur : {name}")
        print("Demonstrations :", len(demos))

        for index, demo in enumerate(demos, 1):

            print(f"\nDemonstration {index}")

            for field in (
                "domain",
                "question",
                "answer"
            ):

                print(
                    f"{field}: "
                    f"{getattr(demo, field, '')}"
                )

    report = {
        "model": MODEL_NAME,
        "strategy": "direct",
        "optimizer": "BootstrapFewShot",
        "training_examples": len(trainset),
        "max_bootstrapped_demos": 4,
        "max_labeled_demos": 4,
        "max_rounds": 1,
        "temperature": 0.0,
        "test_used": False,
        "duration_seconds": duration,
        "predictors": predictors,
        "program_path": str(destination),
        "reload_successful": True
    }

    report_path = output_dir / "optimization_report.json"

    report_path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n=== BILAN OPTIMISATION ===")
    print(f"Duree : {duration:.2f} secondes")
    print("Programme :", destination)
    print("Rapport :", report_path)
    print("[OK] Optimisation terminee")
    print("[OK] Programme sauvegarde")
    print("[OK] Rechargement verifie")
    print("[OK] Ensemble de test preserve")


if __name__ == "__main__":
    main()
