from fractions import Fraction

import pytest

from tools.numeric_variants import (
    TEMPLATES,
    compute_answer,
    generate_numeric_variants
)


@pytest.mark.parametrize("template_id", sorted(TEMPLATES))
def test_generation(template_id):

    variants = generate_numeric_variants(
        template_id, count=2
    )

    assert len(variants) == 2

    assert variants[0].statement != variants[1].statement

    assert variants[0].variant_id != variants[1].variant_id


@pytest.mark.parametrize("template_id", sorted(TEMPLATES))
def test_correct_answers(template_id):

    variants = generate_numeric_variants(
        template_id, count=2
    )

    for variant in variants:

        p = variant.parameters

        if template_id == "linear_equation":
            expected = Fraction(p["c"] - p["b"], p["a"])

        elif template_id == "ohm_law":
            expected = p["r"] * p["i"]

        elif template_id == "joule_effect":
            expected = p["r"] * p["i"] ** 2

        elif template_id == "python_sum":
            expected = p["a"] + p["b"] + p["c"]

        else:
            expected = p["q"] * p["p"]

        assert Fraction(
            variant.expected_answer
        ) == expected


def test_reproducibility():

    first = generate_numeric_variants(
        "ohm_law", count=2, seed=42
    )

    second = generate_numeric_variants(
        "ohm_law", count=2, seed=42
    )

    assert first == second


def test_unique_variants():

    variants = generate_numeric_variants(
        "ohm_law", count=10
    )

    assert len({v.variant_id for v in variants}) == 10

    assert len({v.statement for v in variants}) == 10


def test_metadata():

    variant = generate_numeric_variants(
        "ohm_law", count=1
    )[0]

    assert variant.bloom_level == "Appliquer"
    assert variant.status == "pending_review"
    assert variant.human_validation_required is True
    assert variant.template_id == "ohm_law"


def test_serialization():

    data = generate_numeric_variants(
        "revenue", count=1
    )[0].to_dict()

    assert data["variant_type"] == "numeric"
    assert data["expected_answer"]
    assert data["parameters"]


@pytest.mark.parametrize(
    "count", [0, -1, 11, True, 1.5]
)
def test_invalid_count(count):

    with pytest.raises(ValueError):
        generate_numeric_variants("ohm_law", count=count)


def test_invalid_template():

    with pytest.raises(ValueError):
        generate_numeric_variants("unknown")


def test_invalid_seed():

    with pytest.raises(TypeError):
        generate_numeric_variants("ohm_law", seed="42")


@pytest.mark.parametrize(
    "expression",
    [
        "1/0",
        "x/x",
        "eval('2+3')",
        "(2**10)**10"
    ]
)
def test_restricted_expressions(expression):

    with pytest.raises(ValueError):
        compute_answer(expression)


def test_exact_calculation():

    assert compute_answer("0.1+0.2") == "3/10"
