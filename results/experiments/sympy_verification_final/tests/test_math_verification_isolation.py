import json
from pathlib import Path

import pytest

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise
)

from tools.math_verification_isolation import (
    verify_math_isolated
)


def statement(operation, expression):

    return (
        "Traiter l'instruction mathematique suivante.\n"
        "```math\n"
        + json.dumps({
            "operation": operation,
            "expression": expression
        })
        + "\n```"
    )


def make_qcm(
    expression="2+3*4",
    options=None,
    correct="B"
):

    if options is None:
        options = ["10", "14", "20", "30"]

    data = json.loads(
        Path("results/generated_questions.json")
        .read_text(encoding="utf-8")
    )[0]

    data["content"].update({
        "question": statement("calculate", expression),
        "option_a": options[0],
        "option_b": options[1],
        "option_c": options[2],
        "option_d": options[3],
        "correct_answer": correct,
        "explanation": "Reference mathematique controlee."
    })

    return GeneratedQCM.model_validate(data)


def make_exercise(
    operation="differentiate",
    expression="x^3",
    answer="3*x^2"
):

    data = json.loads(
        Path("results/generated_exercises.json")
        .read_text(encoding="utf-8")
    )[0]

    data["question_type"] = "theorique"

    data["content"].update({
        "statement": statement(operation, expression),
        "expected_answer": answer,
        "explanation": "Reference mathematique controlee.",
        "solution_code": ""
    })

    return GeneratedExercise.model_validate(data)


def test_correct_qcm():

    report = verify_math_isolated(make_qcm())

    assert report.status == "verified", report
    assert report.computed_answer == "14"
    assert report.matching_options == ["B"]


def test_incorrect_qcm():

    report = verify_math_isolated(
        make_qcm(correct="A")
    )

    assert report.status == "incorrect"


def test_ambiguous_qcm():

    report = verify_math_isolated(
        make_qcm(
            expression="1/3+1/6",
            options=["1/3", "1/2", "0.5", "2/3"]
        )
    )

    assert report.status == "ambiguous"
    assert report.matching_options == ["B", "C"]


def test_correct_exercise():

    report = verify_math_isolated(make_exercise())

    assert report.status == "verified", report
    assert report.computed_answer == "3*x**2"


def test_incorrect_exercise():

    report = verify_math_isolated(
        make_exercise(answer="2*x")
    )

    assert report.status == "incorrect"


def test_equation_exercise():

    report = verify_math_isolated(
        make_exercise(
            operation="solve",
            expression="x^2-9=0",
            answer="{3,-3}"
        )
    )

    assert report.status == "verified"


def test_restricted_question():

    report = verify_math_isolated(
        make_qcm(expression="x/x")
    )

    assert report.status == "not_verifiable"


@pytest.mark.parametrize(
    "answer",
    [
        "x/x",
        "sqrt(x)",
        "x^(-2)",
        "(x^10)^10",
        "eval('2+2')"
    ]
)
def test_restricted_answer(answer):

    report = verify_math_isolated(
        make_exercise(answer=answer)
    )

    assert report.status == "requires_human_review"


def test_timeout():

    report = verify_math_isolated(
        make_qcm(),
        timeout_seconds=0.001
    )

    assert report.status == "requires_human_review"
    assert report.issues[0].category == "resource"


def test_missing_backend(monkeypatch):

    from tools import math_verification_isolation

    monkeypatch.setattr(
        math_verification_isolation.os,
        "access",
        lambda *args: False
    )

    report = verify_math_isolated(make_qcm())

    assert report.status == "requires_human_review"


def test_original_content_preserved():

    item = make_qcm()

    before = item.model_dump()

    verify_math_isolated(item)

    assert item.model_dump() == before


def test_invalid_input():

    with pytest.raises(TypeError):

        verify_math_isolated({})


def test_invalid_timeout():

    with pytest.raises(ValueError):

        verify_math_isolated(
            make_qcm(),
            timeout_seconds=0
        )
