import json
import time
from pathlib import Path

from optimization.service import PedagogicalQAService
from optimization.metrics import answer_score


CASES = [
    {
        "domain": "mathematiques",
        "passage": "La derivee de x^n est n*x^(n-1).",
        "question": "Calculer la derivee de x^4.",
        "expected": "4*x^3"
    },
    {
        "domain": "python",
        "passage": "La fonction sum calcule la somme des elements.",
        "question": "Quel est le resultat de sum([3,5,7]) ?",
        "expected": "15"
    },
    {
        "domain": "cybersecurite",
        "passage": "Un VPN permet de creer un tunnel de communication protege.",
        "question": "Quel acronyme designe ce mecanisme ?",
        "expected": "VPN"
    },
    {
        "domain": "genie_electrique",
        "passage": "La loi d'Ohm est U=R*I.",
        "question": "Calculer U en volts pour R=6 et I=4. Donner uniquement le nombre.",
        "expected": "24"
    },
    {
        "domain": "management",
        "passage": "Une ressource limitant la capacite de production constitue un goulot d'etranglement.",
        "question": "Comment appelle-t-on cette ressource limitante ?",
        "expected": "goulot d'etranglement"
    }
]


def main():

    service = PedagogicalQAService(optimized=True)

    records = []

    print("=== VALIDATION REELLE DU SERVICE DSPY ===")
    print("Programme : Predict optimise")
    print("Nombre de scenarios :", len(CASES))

    for index, case in enumerate(CASES, 1):

        print(
            f"\n[{index}/{len(CASES)}] {case['domain']}",
            flush=True
        )

        started = time.perf_counter()

        result = None
        answer = ""
        score = 0.0
        error = None

        try:

            result = service.answer(
                domain=case["domain"],
                passage=case["passage"],
                question=case["question"]
            )

            answer = result["answer"]

            score = answer_score(
                case["domain"],
                case["expected"],
                answer
            )

        except Exception as exc:

            error = f"{type(exc).__name__}: {exc}"[:500]

        duration = round(
            time.perf_counter() - started, 2
        )

        record = {
            **case,
            "answer": answer,
            "score": score,
            "duration_seconds": duration,
            "error": error,
            "service_result": result
        }

        records.append(record)

        print("Question :", case["question"])
        print("Attendu  :", case["expected"])
        print("Obtenu   :", answer)
        print("Score    :", score)
        print("Duree    :", duration, "s")

        if error:
            print("Erreur   :", error)

    correct = int(sum(row["score"] for row in records))

    errors = sum(
        row["error"] is not None for row in records
    )

    report = {
        "experiment": "service_smoke_test",
        "optimized": True,
        "total": len(records),
        "correct": correct,
        "technical_errors": errors,
        "accuracy_percent": 100 * correct / len(records),
        "total_duration_seconds": round(
            sum(row["duration_seconds"] for row in records),
            2
        ),
        "records": records
    }

    destination = Path(
        "results/dspy/service_real_validation.json"
    )

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    destination.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("\n=== BILAN ===")
    print(f"Reponses correctes : {correct}/{len(records)}")
    print("Exactitude :", report["accuracy_percent"], "%")
    print("Erreurs techniques :", errors)
    print("Duree totale :", report["total_duration_seconds"], "s")
    print("Rapport :", destination)


if __name__ == "__main__":
    main()
