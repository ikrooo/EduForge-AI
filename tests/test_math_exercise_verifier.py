import json
from pathlib import Path

import pytest

from agents.generation_schemas import GeneratedExercise

from tools.math_schemas import MathTask

from tools.math_exercise_verifier import (
    verify_math_exercise
)


@pytest.fixture
def reference():

    data = json.loads(
        Path("results/generated_exercises.json")
        .read_text(encoding="utf-8")
    )

    return GeneratedExercise.model_validate(
        data[0]
    )


def make_exercise(reference, statement, answer):

    data = reference.model_dump()

    data["question_type"] = "theorique"

    data["content"].update({
        "statement": (
            statement
            if len(statement) >= 15
            else f"Traiter l'exercice suivant : {statement}"
        ),
        "expected_answer": answer,
        "explanation": (
            "Exercice de reference pour les tests."
        ),
        "solution_code": ""
    })

    return GeneratedExercise.model_validate(data)


# ==========================================
# REPONSES CORRECTES
# ==========================================

@pytest.mark.parametrize(
    "operation,expression,answer",
    [
        ("calculate", "2+3*4", "14"),
        ("calculate", "1/3+1/6", "0.5"),
        ("calculate", "0.1+0.2", "0.3"),
        ("simplify", "2*x+3*x", "5*x"),
        ("simplify", "(x+1)^2", "x^2+2*x+1"),
        ("solve", "2*x+4=10", "{3}"),
        ("solve", "x^2-9=0", "{3, -3}"),
        ("solve", "x^2+1=0", "EmptySet"),
        ("solve", "x=x", "Reals"),
        ("differentiate", "x^3", "3*x^2"),
        ("differentiate", "sin(x)", "cos(x)"),
        ("integrate", "2*x", "x^2+C")
    ]
)
def test_correct_answers(
    reference, operation, expression, answer
):

    item = make_exercise(
        reference,
        expression,
        answer
    )

    task = MathTask(
        operation=operation,
        expression=expression
    )

    report = verify_math_exercise(
        item, task
    )

    assert report.status == "verified", report

    assert report.method == "sympy"
    assert report.human_validation_required is True


# ==========================================
# REPONSES INCORRECTES
# ==========================================

@pytest.mark.parametrize(
    "operation,expression,answer",
    [
        ("calculate", "2+3*4", "20"),
        ("calculate", "1/3+1/6", "1/3"),
        ("simplify", "2*x+3*x", "6*x"),
        ("solve", "x^2-9=0", "{3}"),
        ("solve", "2*x+4=10", "{5}"),
        ("differentiate", "x^3", "2*x"),
        ("integrate", "2*x", "x^3+C")
    ]
)
def test_incorrect_answers(
    reference, operation, expression, answer
):

    item = make_exercise(
        reference,
        expression,
        answer
    )

    task = MathTask(
        operation=operation,
        expression=expression
    )

    report = verify_math_exercise(
        item, task
    )

    assert report.status == "incorrect"
    assert report.issues


# ==========================================
# CAS NON VERIFIABLES
# ==========================================

@pytest.mark.parametrize(
    "operation,expression,answer",
    [
        ("calculate", "1/0", "0"),
        ("solve", "x/x=1", "Reals"),
        ("solve", "x^5=32", "{2}"),
        ("differentiate", "sqrt(x)", "1"),
        ("integrate", "sin(x)", "-cos(x)+C")
    ]
)
def test_restricted_tasks(
    reference, operation, expression, answer
):

    item = make_exercise(
        reference,
        expression,
        answer
    )

    task = MathTask(
        operation=operation,
        expression=expression
    )

    report = verify_math_exercise(
        item, task
    )

    assert report.status == "not_verifiable"


def test_uncertain_answer(reference):

    item = make_exercise(
        reference,
        "Calculer 2+2.",
        "La reponse est quatre."
    )

    task = MathTask(
        operation="calculate",
        expression="2+2"
    )

    report = verify_math_exercise(
        item, task
    )

    assert report.status == "requires_human_review"


# ==========================================
# INTEGRALES DEFINIES
# ==========================================

@pytest.mark.parametrize(
    "answer,status",
    [
        ("4", "verified"),
        ("4.0", "verified"),
        ("6", "incorrect")
    ]
)
def test_definite_integral(
    reference, answer, status
):

    item = make_exercise(
        reference,
        "Integrer 2*x entre 0 et 2.",
        answer
    )

    task = MathTask(
        operation="definite_integral",
        expression="2*x",
        lower="0",
        upper="2"
    )

    report = verify_math_exercise(
        item, task
    )

    assert report.status == status
    assert report.computed_answer == "4"


def test_original_content_preserved(reference):

    item = make_exercise(
        reference,
        "Calculer 2+2.",
        "4"
    )

    task = MathTask(
        operation="calculate",
        expression="2+2"
    )

    before = item.model_dump()

    verify_math_exercise(item, task)

    assert item.model_dump() == before
