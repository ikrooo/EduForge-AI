import json
from pathlib import Path

import dspy

from optimization.lm_config import (
    create_lm,
    MODEL_NAME
)

from optimization.programs import build_program
from optimization.evaluator import evaluate_program


def main():

    output_dir = Path("results/dspy")
    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    lm = create_lm(
        temperature=0.0,
        max_tokens=512
    )

    dspy.configure(lm=lm)

    reports = {}

    print("=== BASELINE DSPY ===")
    print("Modele :", MODEL_NAME)
    print("Temperature : 0.0")
    print("Ensemble : validation")
    print("Exemples par strategie : 10")
    print("Cache : desactive")

    for strategy in ("direct", "reasoning"):

        print(
            f"\n=== STRATEGIE {strategy.upper()} ===",
            flush=True
        )

        program = build_program(strategy)

        report = evaluate_program(
            program=program,
            strategy=strategy,
            split="validation",
            output_path=(
                output_dir
                / f"baseline_{strategy}.json"
            )
        )

        reports[strategy] = report["summary"]

    comparison = {
        "model": MODEL_NAME,
        "temperature": 0.0,
        "max_tokens": 512,
        "split": "validation",
        "cache": False,
        "strategies": reports
    }

    destination = (
        output_dir / "baseline_comparison.json"
    )

    destination.write_text(
        json.dumps(
            comparison,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n=== COMPARAISON FINALE ===")

    for strategy, summary in reports.items():

        print(f"\nStrategie : {strategy}")
        print(
            f"Reponses correctes : "
            f"{summary['correct']}/{summary['total']}"
        )
        print(
            f"Exactitude : "
            f"{summary['accuracy_percent']} %"
        )
        print(
            f"Erreurs techniques : "
            f"{summary['errors']}"
        )
        print(
            f"Duree totale : "
            f"{summary['total_duration_seconds']} s"
        )
        print(
            f"Duree moyenne : "
            f"{summary['average_duration_seconds']} s"
        )

        print("\nResultats par domaine :")

        for domain, result in summary["by_domain"].items():

            print(
                f"{domain:25s} : "
                f"{result['correct']}/{result['total']} "
                f"({result['accuracy_percent']} %)"
            )

    print("\nRapport sauvegarde :", destination)


if __name__ == "__main__":
    main()
