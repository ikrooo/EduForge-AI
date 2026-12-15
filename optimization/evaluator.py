import json
import time

from collections import defaultdict
from pathlib import Path

from optimization.dataset import load_split
from optimization.metrics import answer_score


def summarize_results(records):

    grouped = defaultdict(list)

    for record in records:
        grouped[record["domain"]].append(record)

    total = len(records)
    correct = sum(row["score"] for row in records)

    return {
        "total": total,
        "correct": int(correct),
        "incorrect": total - int(correct),
        "errors": sum(
            row["error"] is not None
            for row in records
        ),
        "accuracy_percent": round(
            100 * correct / total, 2
        ) if total else 0.0,
        "total_duration_seconds": round(
            sum(row["duration_seconds"] for row in records),
            2
        ),
        "average_duration_seconds": round(
            sum(row["duration_seconds"] for row in records)
            / total, 2
        ) if total else 0.0,
        "by_domain": {
            domain: {
                "total": len(rows),
                "correct": int(
                    sum(row["score"] for row in rows)
                ),
                "accuracy_percent": round(
                    100 * sum(row["score"] for row in rows)
                    / len(rows), 2
                )
            }
            for domain, rows in sorted(grouped.items())
        }
    }


def evaluate_program(
    program,
    strategy,
    split="validation",
    output_path=None
):

    rows = load_split(split)

    records = []

    def save_report():

        report = {
            "strategy": strategy,
            "split": split,
            "planned_examples": len(rows),
            "completed_examples": len(records),
            "complete": len(records) == len(rows),
            "summary": summarize_results(records),
            "records": records
        }

        if output_path is not None:

            path = Path(output_path)
            path.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            temporary = path.with_suffix(".tmp")

            temporary.write_text(
                json.dumps(
                    report,
                    ensure_ascii=False,
                    indent=2
                ),
                encoding="utf-8"
            )

            temporary.replace(path)

        return report

    for index, row in enumerate(rows, 1):

        print(
            f"\n[{strategy.upper()}] "
            f"{index}/{len(rows)} | {row['id']} | "
            f"{row['domain']}",
            flush=True
        )

        started = time.perf_counter()

        answer = ""
        score = 0.0
        error = None

        try:

            prediction = program(
                domain=row["domain"],
                passage=row["passage"],
                question=row["question"]
            )

            answer = getattr(
                prediction, "answer", ""
            )

            if not isinstance(answer, str):
                raise TypeError("Reponse non textuelle.")

            if not answer.strip():
                raise ValueError("Reponse vide.")

            score = answer_score(
                row["domain"],
                row["answer"],
                answer
            )

        except Exception as exc:

            error = (
                f"{type(exc).__name__}: {exc}"
            )[:500]

            score = 0.0

        duration = round(
            time.perf_counter() - started,
            2
        )

        record = {
            "id": row["id"],
            "domain": row["domain"],
            "question": row["question"],
            "expected_answer": row["answer"],
            "predicted_answer": answer
                if isinstance(answer, str) else "",
            "score": score,
            "duration_seconds": duration,
            "error": error
        }

        records.append(record)

        save_report()

        print("Question :", row["question"])
        print("Attendu  :", row["answer"])
        print("Obtenu   :", answer)
        print("Score    :", score)
        print(f"Duree    : {duration:.2f} s")

        if error:
            print("Erreur   :", error)

    return save_report()
