import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from agents.generation_schemas import GeneratedQCM

from tools.semantic_variants import (
    validate_reformulation,
    build_semantic_variant,
    SemanticVariantService
)


@pytest.fixture
def qcm():

    rows = json.loads(
        Path("results/generated_questions.json")
        .read_text(encoding="utf-8")
    )

    payload = rows[0]

    payload["content"]["question"] = (
        "Quel est le role d'une variable en Python ?"
    )

    return GeneratedQCM.model_validate(payload)


CANDIDATE = (
    "A quoi sert une variable dans le langage Python ?"
)


def test_valid_reformulation():

    result = validate_reformulation(
        "Calculer la somme des nombres 2 et 3.",
        "Trouver la somme des valeurs 2 et 3."
    )

    assert result


def test_identical_rejected():

    text = "Calculer la somme des nombres."

    with pytest.raises(ValueError):
        validate_reformulation(text, text)


def test_changed_numbers_rejected():

    with pytest.raises(ValueError):
        validate_reformulation(
            "Calculer la somme de 2 et 3.",
            "Calculer la somme de 2 et 4."
        )


def test_removed_numbers_rejected():

    with pytest.raises(ValueError):
        validate_reformulation(
            "Calculer la somme de 2 et 3.",
            "Calculer la somme demandee."
        )


def test_changed_code_rejected():

    with pytest.raises(ValueError):
        validate_reformulation(
            "Observer ce programme :\n```python\nprint(2)\n```",
            "Examiner ce programme :\n```python\nprint(3)\n```"
        )


def test_inline_code_rejected():

    with pytest.raises(ValueError):
        validate_reformulation(
            "Expliquer le role de `sum` en Python.",
            "Expliquer le role de `max` en Python."
        )


@pytest.mark.parametrize(
    "candidate",
    ["", " ", "Court", None, 123]
)
def test_invalid_candidate(candidate):

    with pytest.raises((ValueError, TypeError)):
        validate_reformulation(
            "Expliquer le role d'une variable.",
            candidate
        )


def test_variant_creation(qcm):

    variant = build_semantic_variant(qcm, CANDIDATE)

    assert variant.item.content.question == CANDIDATE
    assert variant.original_id == qcm.question_id
    assert variant.variant_id != qcm.question_id


def test_original_preserved(qcm):

    before = qcm.model_dump()

    build_semantic_variant(qcm, CANDIDATE)

    assert qcm.model_dump() == before


def test_correction_preserved(qcm):

    variant = build_semantic_variant(qcm, CANDIDATE)

    before = qcm.content.model_dump(
        exclude={"question"}
    )

    after = variant.item.content.model_dump(
        exclude={"question"}
    )

    assert before == after


def test_metadata_preserved(qcm):

    variant = build_semantic_variant(qcm, CANDIDATE)

    before = qcm.model_dump(
        exclude={"question_id", "status", "content"}
    )

    after = variant.item.model_dump(
        exclude={"question_id", "status", "content"}
    )

    assert before == after


def test_difficulty_class_preserved(qcm):

    variant = build_semantic_variant(qcm, CANDIDATE)

    assert (
        variant.difficulty_report["estimated_difficulty"]
        == variant.original_difficulty_report[
            "estimated_difficulty"
        ]
    )


def test_pending_review(qcm):

    variant = build_semantic_variant(qcm, CANDIDATE)

    assert variant.item.status == "pending_review"


def test_reproducible_identifier(qcm):

    first = build_semantic_variant(qcm, CANDIDATE)
    second = build_semantic_variant(qcm, CANDIDATE)

    assert first.variant_id == second.variant_id


def test_serialization(qcm):

    variant = build_semantic_variant(qcm, CANDIDATE)

    data = variant.to_dict()

    assert data["variant_type"] == "semantic"
    assert data["human_validation_required"] is True
    assert data["semantic_equivalence_verified"] is False

    json.dumps(data, ensure_ascii=False)


def test_service_mocked(qcm):

    predictor = Mock(
        return_value=SimpleNamespace(
            reformulated_statement=CANDIDATE
        )
    )

    service = SemanticVariantService(
        lm=Mock(),
        predictor=predictor
    )

    variant = service.generate(qcm)

    assert variant.item.content.question == CANDIDATE

    predictor.assert_called_once_with(
        statement=qcm.content.question,
        concept=qcm.concept
    )


@pytest.mark.parametrize(
    "placeholder",
    [
        "{program_code}",
        "{answer}",
        "{reformulated_statement}"
    ]
)
def test_embedded_placeholder_rejected(placeholder):

    original = (
        "Quel est le resultat du programme suivant ?"
    )

    candidate = (
        "Determiner le resultat du programme suivant : "
        + placeholder
    )

    with pytest.raises(ValueError, match="Placeholder"):
        validate_reformulation(original, candidate)
