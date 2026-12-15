import json
import sys
from dataclasses import asdict


def main():

    from tools.math_schemas import MathTask
    from tools.math_executor import execute_math_task

    raw = sys.stdin.read(8193)

    if len(raw) > 8192:
        raise ValueError("Instruction trop longue.")

    task = MathTask.model_validate_json(raw)

    result = execute_math_task(task)

    payload = json.dumps(
        asdict(result),
        ensure_ascii=False
    )

    if len(payload.encode("utf-8")) > 16384:
        raise ValueError("Resultat trop volumineux.")

    print(payload)


if __name__ == "__main__":
    main()
