import json
from pathlib import Path

import pytest

from agents.generation_schemas import GeneratedQCM

from tools.qcm_variants import (
    get_options,
    check_shuffle_compatibility,
    generate_qcm_variants
)


@pytest.fixture
def qcm():

    rows = json.loads(
        Path("results/generated_questions.json")
        .read_text(encoding="utf-8")
    )

    payload = rows[0]

    payload["content"].update({
        "question": "Quel mot-cle permet de definir une fonction Python ?",
        "option_a": "def",
        "option_b": "for",
        "option_c": "if",
        "option_d": "while",
        "correct_answer": "A",
        "explanation": "Le mot-cle def permet de definir une fonction."
    })

    return GeneratedQCM.model_validate(payload)


def test_compatible_qcm(qcm):

    assert check_shuffle_compatibility(qcm)


@pytest.mark.parametrize("count", [1, 3, 10, 23])
def test_variant_count(qcm, count):

    variants = generate_qcm_variants(qcm, count=count)

    assert len(variants) == count


def test_original_preserved(qcm):

    before = qcm.model_dump()

    generate_qcm_variants(qcm, count=5)

    assert qcm.model_dump() == before


def test_correct_answer_preserved(qcm):

    original = get_options(qcm)[qcm.content.correct_answer]

    for variant in generate_qcm_variants(qcm, count=23):

        options = get_options(variant.item)

        assert options[
            variant.item.content.correct_answer
        ] == original


def test_all_options_preserved(qcm):

    original = set(get_options(qcm).values())

    for variant in generate_qcm_variants(qcm, count=23):

        assert set(get_options(variant.item).values()) == original


def test_unique_variants(qcm):

    variants = generate_qcm_variants(qcm, count=23)

    orders = {
        tuple(get_options(v.item).values())
        for v in variants
    }

    assert len(orders) == 23


def test_original_order_excluded(qcm):

    original = get_options(qcm)

    for variant in generate_qcm_variants(qcm, count=23):

        assert get_options(variant.item) != original


def test_reproducibility(qcm):

    first = generate_qcm_variants(qcm, count=5, seed=42)

    second = generate_qcm_variants(qcm, count=5, seed=42)

    assert [v.to_dict() for v in first] == [
        v.to_dict() for v in second
    ]


def test_unique_identifiers(qcm):

    variants = generate_qcm_variants(qcm, count=23)

    ids = {variant.variant_id for variant in variants}

    assert len(ids) == 23
    assert qcm.question_id not in ids


def test_metadata_preserved(qcm):

    variant = generate_qcm_variants(qcm)[0]

    assert variant.original_id == qcm.question_id
    assert variant.item.concept == qcm.concept
    assert variant.item.source_id == qcm.source_id
    assert variant.item.bloom_level == qcm.bloom_level
    assert variant.item.difficulty == qcm.difficulty
    assert variant.item.learning_objective == qcm.learning_objective
    assert variant.item.evidence == qcm.evidence


def test_pending_review_status(qcm):

    variant = generate_qcm_variants(qcm)[0]

    assert variant.item.status == "pending_review"


def test_difficulty_preserved(qcm):

    variants = generate_qcm_variants(qcm, count=5)

    scores = {
        variant.difficulty_report["score"]
        for variant in variants
    }

    assert len(scores) == 1


@pytest.mark.parametrize(
    "count",
    [0, -1, 24, 1.5, True]
)
def test_invalid_count(qcm, count):

    with pytest.raises(ValueError):
        generate_qcm_variants(qcm, count=count)


def test_invalid_seed(qcm):

    with pytest.raises(TypeError):
        generate_qcm_variants(qcm, seed="42")


@pytest.mark.parametrize(
    "explanation",
    [
        "La reponse A est correcte.",
        "Les options B et C sont incorrectes.",
        "Toutes les reponses sont correctes.",
        "La proposition precedente est correcte."
    ]
)
def test_position_dependent_explanation(qcm, explanation):

    item = qcm.model_copy(
        update={
            "content": qcm.content.model_copy(
                update={"explanation": explanation}
            )
        }
    )

    with pytest.raises(ValueError):
        generate_qcm_variants(item)


def test_serialization(qcm):

    data = generate_qcm_variants(qcm)[0].to_dict()

    assert data["variant_type"] == "option_shuffle"
    assert data["human_validation_required"] is True

    json.dumps(data, ensure_ascii=False)


def test_unsupported_content():

    with pytest.raises(TypeError):
        generate_qcm_variants(None)
