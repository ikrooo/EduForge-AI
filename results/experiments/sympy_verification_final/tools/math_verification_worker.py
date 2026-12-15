import json
import sys

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise
)

from tools.math_task_extractor import extract_math_task
from tools.math_response_guard import check_math_response
from tools.math_statement_guard import check_math_statement

from tools.math_qcm_verifier import verify_math_qcm
from tools.math_exercise_verifier import verify_math_exercise

from tools.verification_schemas import (
    ScientificVerificationReport
)


def verify_payload(payload):

    category = payload["category"]

    if category == "qcm":

        item = GeneratedQCM.model_validate(
            payload["content"]
        )

        statement = item.content.question

        answers = [
            item.content.option_a,
            item.content.option_b,
            item.content.option_c,
            item.content.option_d
        ]

    elif category == "exercise":

        item = GeneratedExercise.model_validate(
            payload["content"]
        )

        statement = item.content.statement

        answers = [
            item.content.expected_answer
        ]

    else:

        raise ValueError("Categorie inconnue.")

    extraction = extract_math_task(statement)

    if extraction.status != "found":

        return ScientificVerificationReport(
            content_id=item.question_id,
            method="sympy",
            status="not_verifiable",
            explanation=extraction.explanation
        )

    statement_guard = check_math_statement(statement)

    if not statement_guard.allowed:

        return ScientificVerificationReport(
            content_id=item.question_id,
            method="sympy",
            status="requires_human_review",
            explanation=statement_guard.explanation
        )

    task = extraction.task

    for index, answer in enumerate(answers, 1):

        guard = check_math_response(
            task, answer
        )

        if not guard.allowed:

            return ScientificVerificationReport(
                content_id=item.question_id,
                method="sympy",
                status="requires_human_review",
                explanation=(
                    f"Reponse {index} hors domaine : "
                    + guard.explanation
                )
            )

    if isinstance(item, GeneratedQCM):

        return verify_math_qcm(item, task)

    return verify_math_exercise(item, task)


def main():

    raw = sys.stdin.buffer.read(65537)

    if len(raw) > 65536:

        raise ValueError("Instruction trop volumineuse.")

    payload = json.loads(raw.decode("utf-8"))

    report = verify_payload(payload)

    output = report.model_dump_json().encode("utf-8")

    if len(output) + 1 > 16384:

        raise ValueError("Rapport trop volumineux.")

    sys.stdout.buffer.write(output + b"\n")


if __name__ == "__main__":
    main()
