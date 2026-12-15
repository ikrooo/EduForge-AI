import json
from pathlib import Path

import pytest

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise
)

from tools.difficulty_estimator import (
    count_patterns,
    estimate_factors,
    estimate_content_difficulty
)


@pytest.fixture
def qcm():

    data = json.loads(
        Path("results/generated_questions.json")
        .read_text(encoding="utf-8")
    )

    return GeneratedQCM.model_validate(data[0])


@pytest.fixture
def exercise():

    data = json.loads(
        Path("results/generated_exercises.json")
        .read_text(encoding="utf-8")
    )

    return GeneratedExercise.model_validate(data[0])


def test_pattern_count():

    assert count_patterns(
        "calculer une tension",
        (r"\bcalculer\b", r"\btension\b")
    ) == 2


def test_qcm_factors(qcm):

    factors = estimate_factors(qcm)

    assert factors.autonomy == 20
    assert 0 <= factors.bloom <= 100
    assert 0 <= factors.reasoning <= 100
    assert 0 <= factors.technical <= 100
    assert 0 <= factors.prerequisites <= 100


def test_exercise_factors(exercise):

    factors = estimate_factors(exercise)

    assert 0 <= factors.autonomy <= 100


def test_qcm_report(qcm):

    report = estimate_content_difficulty(qcm)

    assert report.requested_difficulty == qcm.difficulty
    assert 0 <= report.score <= 100
    assert report.human_validation_required is True


def test_exercise_report(exercise):

    report = estimate_content_difficulty(exercise)

    assert report.requested_difficulty == exercise.difficulty
    assert 0 <= report.score <= 100


def test_deterministic_estimation(qcm):

    assert (
        estimate_content_difficulty(qcm)
        == estimate_content_difficulty(qcm)
    )


def test_requested_level_independent(qcm):

    easy = qcm.model_copy(
        update={"difficulty": "Facile"}
    )

    difficult = qcm.model_copy(
        update={"difficulty": "Difficile"}
    )

    assert (
        estimate_content_difficulty(easy).score
        == estimate_content_difficulty(difficult).score
    )


def test_original_preserved(qcm):

    before = qcm.model_dump()

    estimate_content_difficulty(qcm)

    assert qcm.model_dump() == before


def test_unsupported_content():

    with pytest.raises(TypeError):
        estimate_factors(None)


def test_report_serialization(qcm):

    report = estimate_content_difficulty(qcm).to_dict()

    assert "factors" in report
    assert "contributions" in report
    assert "recommendation" in report
    assert "aligned" in report


def test_complex_reasoning(qcm):

    simple = qcm.model_copy(
        update={
            "content": qcm.content.model_copy(
                update={
                    "question":
                        "Quelle est la definition d'une variable ?"
                }
            )
        }
    )

    complex_item = qcm.model_copy(
        update={
            "content": qcm.content.model_copy(
                update={
                    "question":
                        "Concevoir un algorithme puis justifier "
                        "les conditions et les boucles utilisees."
                }
            )
        }
    )

    assert (
        estimate_factors(complex_item).reasoning
        > estimate_factors(simple).reasoning
    )
