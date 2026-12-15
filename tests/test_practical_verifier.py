import json

from pathlib import Path

import pytest

from agents.generation_schemas import GeneratedExercise

from tools.answer_comparator import answers_match
from tools.practical_verifier import verify_practical_exercise
from tools.verification_schemas import SandboxLimits


@pytest.fixture
def exercise():

    data = json.loads(
        Path("results/generated_exercises.json")
        .read_text(encoding="utf-8")
    )

    return GeneratedExercise.model_validate(
        next(
            item for item in data
            if item["question_type"] == "pratique"
        )
    )


def modify_exercise(item, **changes):

    data = item.model_dump()

    data["content"].update(changes)

    return GeneratedExercise.model_validate(data)


# ==========================================
# COMPARAISON DES REPONSES
# ==========================================

@pytest.mark.parametrize(
    "expected,computed",
    [
        ("30", "30"),
        ("30", "30.0"),
        ("30.00", "30"),
        ("12,5", "12.5"),
        ("1000", "1e3"),
        ("-5", "-5.0"),
        ("Admis", "Admis\n"),
        ("1\n2\n3", "1\n2\n3\n")
    ]
)
def test_matching_answers(expected, computed):

    assert answers_match(expected, computed)


@pytest.mark.parametrize(
    "expected,computed",
    [
        ("30", "32"),
        ("12.5", "12.6"),
        ("Admis", "Ajourné"),
        ("Admis", "admis"),
        ("", ""),
        ("30", "")
    ]
)
def test_different_answers(expected, computed):

    assert not answers_match(expected, computed)


# ==========================================
# VERIFICATION SCIENTIFIQUE
# ==========================================

def test_real_generated_exercise(exercise):

    report = verify_practical_exercise(exercise)

    assert report.status == "verified", report
    assert report.expected_answer == "30"
    assert report.computed_answer == "30"
    assert report.execution.isolation_active
    assert report.human_validation_required is True


def test_incorrect_expected_answer(exercise):

    item = modify_exercise(
        exercise,
        expected_answer="35"
    )

    report = verify_practical_exercise(item)

    assert report.status == "incorrect"
    assert report.computed_answer == "30"
    assert report.expected_answer == "35"


def test_incorrect_solution_code(exercise):

    item = modify_exercise(
        exercise,
        solution_code="print(20)"
    )

    report = verify_practical_exercise(item)

    assert report.status == "incorrect"
    assert report.computed_answer == "20"


def test_missing_solution(exercise):

    item = modify_exercise(
        exercise,
        solution_code=""
    )

    report = verify_practical_exercise(item)

    assert report.status == "not_verifiable"
    assert report.execution is None


def test_forbidden_solution(exercise):

    item = modify_exercise(
        exercise,
        solution_code="import os"
    )

    report = verify_practical_exercise(item)

    assert report.status == "requires_human_review"
    assert report.execution is None


def test_syntax_error(exercise):

    item = modify_exercise(
        exercise,
        solution_code="print("
    )

    report = verify_practical_exercise(item)

    assert report.status == "requires_human_review"
    assert not report.static_analysis.syntax_valid


def test_runtime_error(exercise):

    item = modify_exercise(
        exercise,
        solution_code="print(1 / 0)"
    )

    report = verify_practical_exercise(item)

    assert report.status == "requires_human_review"
    assert report.execution.status == "runtime_error"


def test_missing_output(exercise):

    item = modify_exercise(
        exercise,
        solution_code="total = 30"
    )

    report = verify_practical_exercise(item)

    assert report.status == "not_verifiable"


def test_timeout(exercise):

    item = modify_exercise(
        exercise,
        solution_code="while True:\n    pass"
    )

    report = verify_practical_exercise(
        item,
        SandboxLimits(timeout_seconds=0.5)
    )

    assert report.status == "requires_human_review"
    assert report.execution.status == "timeout"


def test_theoretical_exercise():

    data = json.loads(
        Path("results/generated_exercises.json")
        .read_text(encoding="utf-8")
    )

    item = GeneratedExercise.model_validate(
        next(
            e for e in data
            if e["question_type"] == "theorique"
        )
    )

    report = verify_practical_exercise(item)

    assert report.status == "not_applicable"


def test_metadata_preserved(exercise):

    before = exercise.model_dump()

    verify_practical_exercise(exercise)

    assert exercise.model_dump() == before
