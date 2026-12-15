import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pydantic import ValidationError

from config import RESULTS_DIR, MAX_RETRIES

from agents.schemas import LearningObjective

from agents.generation_schemas import (
    QCMContent,
    ExerciseContent,
    SummaryContent
)

from agents.generator import (
    validate_input,
    generate_qcm,
    generate_exercise,
    generate_summary
)


@pytest.fixture
def qcm_data():
    return {
        "question": "Quel est le role d'une variable ?",
        "option_a": "Associer un nom a une valeur",
        "option_b": "Supprimer un programme",
        "option_c": "Installer une bibliotheque",
        "option_d": "Fermer Python",
        "correct_answer": "A",
        "explanation": (
            "Une variable associe un nom a une valeur."
        )
    }


@pytest.fixture
def exercise_data():
    return {
        "statement": (
            "Calculer la somme des entiers de 1 a 5."
        ),
        "expected_answer": "15",
        "explanation": (
            "On additionne les cinq premiers entiers."
        ),
        "solution_code": "print(sum(range(1, 6)))"
    }


@pytest.fixture
def summary_data():
    return {
        "title": "Les variables en Python",
        "definition": (
            "Une variable associe un nom a une valeur."
        ),
        "key_points": [
            "Une variable possede un nom.",
            "Le symbole = realise une affectation.",
            "Une variable peut changer de valeur."
        ],
        "example": "age = 20",
        "common_mistakes": [
            "Utiliser une variable non definie.",
            "Confondre = et ==."
        ],
        "takeaway": (
            "Une variable permet de reutiliser une valeur."
        )
    }


@pytest.fixture
def source_data():

    analysis = json.loads(
        (RESULTS_DIR / "analysis_cours_reel.json")
        .read_text(encoding="utf-8")
    )

    chunks = json.loads(
        (RESULTS_DIR / "real_course_chunks.json")
        .read_text(encoding="utf-8")
    )

    objective = LearningObjective.model_validate(
        analysis["objectives"][0]
    )

    chunk = next(
        c for c in chunks
        if c["chunk_id"] == objective.source_id
    )

    return objective, chunk


def mock_llm(*responses):

    llm = Mock()
    model = Mock()

    llm.model_copy.return_value.bind.return_value = model

    model.invoke.side_effect = [
        SimpleNamespace(
            content=json.dumps(response)
        )
        for response in responses
    ]

    return llm, model


# ==========================================
# TESTS DES SCHEMAS QCM
# ==========================================

def test_valid_qcm(qcm_data):
    result = QCMContent.model_validate(qcm_data)
    assert result.correct_answer == "A"


def test_duplicate_options(qcm_data):
    qcm_data["option_b"] = qcm_data["option_a"]

    with pytest.raises(ValidationError):
        QCMContent.model_validate(qcm_data)


def test_normalized_duplicate_options(qcm_data):
    qcm_data["option_b"] = (
        "  ASSOCIER UN NOM A UNE VALEUR  "
    )

    with pytest.raises(ValidationError):
        QCMContent.model_validate(qcm_data)


def test_invalid_answer_letter(qcm_data):
    qcm_data["correct_answer"] = "E"

    with pytest.raises(ValidationError):
        QCMContent.model_validate(qcm_data)


def test_empty_question(qcm_data):
    qcm_data["question"] = ""

    with pytest.raises(ValidationError):
        QCMContent.model_validate(qcm_data)


def test_empty_option(qcm_data):
    qcm_data["option_c"] = ""

    with pytest.raises(ValidationError):
        QCMContent.model_validate(qcm_data)


def test_extra_qcm_field(qcm_data):
    qcm_data["unexpected"] = "invalid"

    with pytest.raises(ValidationError):
        QCMContent.model_validate(qcm_data)


# ==========================================
# TESTS DES SCHEMAS EXERCICES
# ==========================================

def test_valid_exercise(exercise_data):
    result = ExerciseContent.model_validate(
        exercise_data
    )

    assert result.expected_answer == "15"


def test_empty_statement(exercise_data):
    exercise_data["statement"] = ""

    with pytest.raises(ValidationError):
        ExerciseContent.model_validate(
            exercise_data
        )


def test_empty_expected_answer(exercise_data):
    exercise_data["expected_answer"] = ""

    with pytest.raises(ValidationError):
        ExerciseContent.model_validate(
            exercise_data
        )


def test_theoretical_exercise_without_code(
    exercise_data
):
    exercise_data["solution_code"] = ""

    result = ExerciseContent.model_validate(
        exercise_data
    )

    assert result.solution_code == ""


# ==========================================
# TESTS DES FICHES DE REVISION
# ==========================================

def test_valid_summary(summary_data):
    result = SummaryContent.model_validate(
        summary_data
    )

    assert len(result.key_points) == 3


def test_insufficient_key_points(summary_data):
    summary_data["key_points"] = ["Un seul point"]

    with pytest.raises(ValidationError):
        SummaryContent.model_validate(
            summary_data
        )


def test_excessive_key_points(summary_data):
    summary_data["key_points"] = [
        str(i) for i in range(7)
    ]

    with pytest.raises(ValidationError):
        SummaryContent.model_validate(
            summary_data
        )


def test_insufficient_common_mistakes(summary_data):
    summary_data["common_mistakes"] = []

    with pytest.raises(ValidationError):
        SummaryContent.model_validate(
            summary_data
        )


# ==========================================
# TESTS DE VALIDATION DES SOURCES
# ==========================================

def test_valid_source_input(source_data):
    objective, chunk = source_data
    validate_input(objective, chunk)


def test_mismatched_source(source_data):
    objective, chunk = source_data

    invalid = dict(chunk)
    invalid["chunk_id"] = "unknown_source"

    with pytest.raises(ValueError):
        validate_input(objective, invalid)


def test_fabricated_evidence(source_data):
    objective, chunk = source_data

    invalid = objective.model_copy(
        update={
            "evidence": (
                "Cette preuve est totalement inventee."
            )
        }
    )

    with pytest.raises(ValueError):
        validate_input(invalid, chunk)


def test_unsupported_concept(source_data):
    objective, chunk = source_data

    invalid = objective.model_copy(
        update={"concept": "astronomie"}
    )

    with pytest.raises(ValueError):
        validate_input(invalid, chunk)


# ==========================================
# TESTS DES FONCTIONS DE GENERATION
# ==========================================

def test_generate_qcm(source_data, qcm_data):
    objective, chunk = source_data
    llm, model = mock_llm(qcm_data)

    result = generate_qcm(
        objective, chunk, llm=llm
    )

    assert result.status == "pending_review"
    assert result.question_id.startswith("QCM-")
    assert result.source_id == objective.source_id
    assert result.evidence == objective.evidence
    assert result.bloom_level == objective.bloom_level
    assert result.difficulty == "Facile"
    assert model.invoke.call_count == 1


def test_invalid_difficulty(source_data):
    objective, chunk = source_data

    with pytest.raises(ValueError):
        generate_qcm(
            objective,
            chunk,
            difficulty="Inconnue"
        )


def test_qcm_retry(source_data, qcm_data):
    objective, chunk = source_data

    invalid = dict(qcm_data)
    invalid["correct_answer"] = "Z"

    llm, model = mock_llm(invalid, qcm_data)

    result = generate_qcm(
        objective, chunk, llm=llm
    )

    assert result.content.correct_answer == "A"
    assert model.invoke.call_count == 2


def test_qcm_retry_exhausted(source_data, qcm_data):
    objective, chunk = source_data

    invalid = dict(qcm_data)
    invalid["correct_answer"] = "Z"

    llm, model = mock_llm(
        *([invalid] * MAX_RETRIES)
    )

    with pytest.raises(RuntimeError):
        generate_qcm(
            objective, chunk, llm=llm
        )

    assert model.invoke.call_count == MAX_RETRIES


def test_generate_exercise(
    source_data, exercise_data
):
    objective, chunk = source_data
    llm, model = mock_llm(exercise_data)

    result = generate_exercise(
        objective,
        chunk,
        exercise_type="pratique",
        llm=llm
    )

    assert result.question_type == "pratique"
    assert result.status == "pending_review"
    assert result.source_id == objective.source_id
    assert result.question_id.startswith("EX-")


def test_invalid_exercise_type(source_data):
    objective, chunk = source_data

    with pytest.raises(ValueError):
        generate_exercise(
            objective,
            chunk,
            exercise_type="inconnu"
        )


def test_exercise_syntax_retry(
    source_data, exercise_data
):
    objective, chunk = source_data

    invalid = dict(exercise_data)
    invalid["solution_code"] = "for i in :"

    llm, model = mock_llm(invalid, exercise_data)

    result = generate_exercise(
        objective,
        chunk,
        exercise_type="pratique",
        llm=llm
    )

    assert result.content.solution_code == (
        exercise_data["solution_code"]
    )

    assert model.invoke.call_count == 2


def test_generate_summary(
    source_data, summary_data
):
    objective, chunk = source_data
    llm, model = mock_llm(summary_data)

    result = generate_summary(
        objective, chunk, llm=llm
    )

    assert result.status == "pending_review"
    assert result.summary_id.startswith("SUM-")
    assert result.source_id == objective.source_id
    assert len(result.content.key_points) == 3
