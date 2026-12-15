import json
from pathlib import Path

import pytest

from agents.generation_schemas import GeneratedQCM

from tools.math_schemas import MathTask

from tools.math_qcm_verifier import verify_math_qcm

from tools.math_answer_comparator import (
    compare_solution_sets
)


@pytest.fixture
def reference():

    data = json.loads(
        Path("results/generated_questions.json")
        .read_text(encoding="utf-8")
    )[0]

    return GeneratedQCM.model_validate(data)


def make_qcm(
    reference,
    question,
    options,
    correct="B"
):

    data = reference.model_dump()

    data["content"].update({
        "question": question,
        "option_a": options[0],
        "option_b": options[1],
        "option_c": options[2],
        "option_d": options[3],
        "correct_answer": correct,
        "explanation": "QCM de reference pour les tests."
    })

    return GeneratedQCM.model_validate(data)


@pytest.mark.parametrize(
    "expected,proposed,equivalent",
    [
        ("{3}", "{3}", True),
        ("{-3, 3}", "{3, -3}", True),
        ("{2, 3}", "{2}", False),
        ("{1/2}", "{0.5}", True),
        ("{-2, 2}", "{-2, 3}", False),
        ("Reals", "Reals", True),
        ("EmptySet", "EmptySet", True)
    ]
)
def test_solution_sets(
    expected, proposed, equivalent
):

    result = compare_solution_sets(
        expected,
        proposed
    )

    assert result.equivalent is equivalent


@pytest.mark.parametrize(
    "options,correct,status,matching",
    [
        (
            ["10", "14", "20", "30"],
            "B",
            "verified",
            ["B"]
        ),
        (
            ["10", "14", "20", "30"],
            "A",
            "incorrect",
            ["B"]
        ),
        (
            ["10", "14", "14.0", "30"],
            "B",
            "ambiguous",
            ["B", "C"]
        ),
        (
            ["10", "15", "20", "30"],
            "B",
            "incorrect",
            []
        ),
        (
            ["10", "14", "inconnu", "30"],
            "B",
            "requires_human_review",
            ["B"]
        )
    ]
)
def test_arithmetic_qcm(
    reference,
    options,
    correct,
    status,
    matching
):

    item = make_qcm(
        reference,
        "Calculer 2+3*4.",
        options,
        correct
    )

    task = MathTask(
        operation="calculate",
        expression="2+3*4"
    )

    report = verify_math_qcm(item, task)

    assert report.status == status
    assert report.matching_options == matching
    assert report.computed_answer == "14"
    assert report.human_validation_required


def test_fraction_ambiguity(reference):

    item = make_qcm(
        reference,
        "Calculer 1/3+1/6.",
        ["1/3", "1/2", "0.5", "2/3"]
    )

    task = MathTask(
        operation="calculate",
        expression="1/3+1/6"
    )

    report = verify_math_qcm(item, task)

    assert report.status == "ambiguous"
    assert report.matching_options == ["B", "C"]


def test_symbolic_qcm(reference):

    item = make_qcm(
        reference,
        "Simplifier (x+1)^2.",
        [
            "x^2",
            "x^2+2*x+1",
            "x+1",
            "2*x"
        ]
    )

    task = MathTask(
        operation="simplify",
        expression="(x+1)^2"
    )

    report = verify_math_qcm(item, task)

    assert report.status == "verified"


def test_equation_qcm(reference):

    item = make_qcm(
        reference,
        "Resoudre x^2-9=0.",
        [
            "{3}",
            "{3, -3}",
            "{-3}",
            "{0}"
        ]
    )

    task = MathTask(
        operation="solve",
        expression="x^2-9=0"
    )

    report = verify_math_qcm(item, task)

    assert report.status == "verified"
    assert report.computed_answer == "{-3, 3}"


def test_derivative_qcm(reference):

    item = make_qcm(
        reference,
        "Calculer la derivee de x^3.",
        ["x^2", "3*x^2", "3*x", "x^3"]
    )

    task = MathTask(
        operation="differentiate",
        expression="x^3"
    )

    report = verify_math_qcm(item, task)

    assert report.status == "verified"


def test_integral_qcm(reference):

    item = make_qcm(
        reference,
        "Integrer 2*x entre 0 et 2.",
        ["2", "4", "6", "8"]
    )

    task = MathTask(
        operation="definite_integral",
        expression="2*x",
        lower="0",
        upper="2"
    )

    report = verify_math_qcm(item, task)

    assert report.status == "verified"


def test_invalid_task(reference):

    item = make_qcm(
        reference,
        "Calculer 1/0.",
        ["0", "1", "2", "3"]
    )

    task = MathTask(
        operation="calculate",
        expression="1/0"
    )

    report = verify_math_qcm(item, task)

    assert report.status == "not_verifiable"


def test_restricted_domain(reference):

    item = make_qcm(
        reference,
        "Resoudre x/x=1.",
        ["{0}", "{1}", "{2}", "Reals"]
    )

    task = MathTask(
        operation="solve",
        expression="x/x=1"
    )

    report = verify_math_qcm(item, task)

    assert report.status == "not_verifiable"


def test_original_content_preserved(reference):

    item = make_qcm(
        reference,
        "Calculer 2+2.",
        ["2", "4", "6", "8"]
    )

    task = MathTask(
        operation="calculate",
        expression="2+2"
    )

    before = item.model_dump()

    verify_math_qcm(item, task)

    assert item.model_dump() == before
