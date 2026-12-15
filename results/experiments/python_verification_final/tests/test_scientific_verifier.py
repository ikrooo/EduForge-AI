import json

from pathlib import Path
from unittest.mock import Mock

import pytest

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary
)

from tools.verification_schemas import SandboxLimits

import tools.scientific_verifier as verifier


RESULTS = Path("results")


def load_json(filename):

    return json.loads(
        (RESULTS / filename).read_text(
            encoding="utf-8"
        )
    )


@pytest.fixture
def qcm():

    return GeneratedQCM.model_validate(
        load_json("generated_questions.json")[1]
    )


@pytest.fixture
def practical():

    return GeneratedExercise.model_validate(
        next(
            e for e in load_json(
                "generated_exercises.json"
            )
            if e["question_type"] == "pratique"
        )
    )


@pytest.fixture
def theoretical():

    return GeneratedExercise.model_validate(
        next(
            e for e in load_json(
                "generated_exercises.json"
            )
            if e["question_type"] == "theorique"
        )
    )


@pytest.fixture
def summary():

    return GeneratedSummary.model_validate(
        load_json("generated_summary.json")
    )


def test_qcm_dispatch(qcm, monkeypatch):

    mock = Mock()

    monkeypatch.setattr(
        verifier,
        "verify_qcm",
        mock
    )

    limits = SandboxLimits()

    verifier.verify_content(qcm, limits)

    mock.assert_called_once_with(qcm, limits)


def test_practical_dispatch(practical, monkeypatch):

    mock = Mock()

    monkeypatch.setattr(
        verifier,
        "verify_practical_exercise",
        mock
    )

    limits = SandboxLimits()

    verifier.verify_content(practical, limits)

    mock.assert_called_once_with(practical, limits)


def test_theoretical_content(theoretical):

    report = verifier.verify_content(theoretical)

    assert report.status == "not_applicable"
    assert report.method == "none"
    assert report.human_validation_required is True


def test_summary_content(summary):

    report = verifier.verify_content(summary)

    assert report.status == "not_applicable"
    assert report.method == "none"
    assert report.human_validation_required is True


def test_unsupported_content():

    with pytest.raises(TypeError):

        verifier.verify_content({})


def test_real_practical_verification(practical):

    report = verifier.verify_content(practical)

    assert report.status == "verified"
    assert report.computed_answer == "30"


def test_real_incomplete_qcm(qcm):

    report = verifier.verify_content(qcm)

    assert report.status == "not_verifiable"


def test_original_content_preserved(practical):

    before = practical.model_dump()

    verifier.verify_content(practical)

    assert practical.model_dump() == before
