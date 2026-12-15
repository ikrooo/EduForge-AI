from types import SimpleNamespace

import pytest

from optimization.metrics import (
    normalize_text,
    normalize_math,
    math_equivalent,
    answer_score,
    pedagogical_metric
)


@pytest.mark.parametrize(
    "value,expected",
    [
        ("Confidentialité", "confidentialite"),
        ("  Pare-feu  ", "pare-feu"),
        ("PLAN.", "plan"),
        ("  Chemin   critique ", "chemin critique"),
        ("Intégrité", "integrite")
    ]
)
def test_text_normalization(value, expected):

    assert normalize_text(value) == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        ("x^2", "x**2"),
        ("2×3", "2*3"),
        ("4÷2", "4/2"),
        ("0,5", "0.5")
    ]
)
def test_math_normalization(value, expected):

    assert normalize_math(value) == expected


@pytest.mark.parametrize(
    "expected,predicted",
    [
        ("14", "14"),
        ("1/2", "0.5"),
        ("3*x^2", "3*x**2"),
        ("x^2+4*x+4", "(x+2)^2"),
        ("0.3", "0.1+0.2")
    ]
)
def test_equivalent_math(expected, predicted):

    assert math_equivalent(expected, predicted)


@pytest.mark.parametrize(
    "expected,predicted",
    [
        ("14", "15"),
        ("1/2", "1/3"),
        ("3*x^2", "2*x"),
        ("20", "200")
    ]
)
def test_different_math(expected, predicted):

    assert not math_equivalent(expected, predicted)


@pytest.mark.parametrize(
    "predicted",
    [
        "x/x",
        "1/0",
        "sqrt(x)",
        "eval('14')",
        "(x^10)^10",
        "",
        None
    ]
)
def test_restricted_math(predicted):

    assert not math_equivalent("14", predicted)


@pytest.mark.parametrize(
    "domain,expected,predicted,score",
    [
        ("mathematiques", "14", "14", 1.0),
        ("mathematiques", "14", "15", 0.0),
        ("python", "5", "5", 1.0),
        ("python", "5", "6", 0.0),
        ("cybersecurite", "integrite", "Intégrité", 1.0),
        ("cybersecurite", "IDS", "IPS", 0.0),
        ("genie_electrique", "20", "20.0", 1.0),
        ("genie_electrique", "onduleur", "Onduleur", 1.0),
        ("management", "Plan", "plan", 1.0),
        ("management", "Plan", "Do", 0.0),
        ("management", "KPI", "KPI incorrect", 0.0),
        ("management", "500", "500 MAD", 0.0)
    ]
)
def test_domain_scores(
    domain, expected, predicted, score
):

    assert answer_score(
        domain, expected, predicted
    ) == score


def test_dspy_metric_correct():

    example = SimpleNamespace(
        domain="cybersecurite",
        answer="confidentialite"
    )

    prediction = SimpleNamespace(
        answer="Confidentialité"
    )

    assert pedagogical_metric(
        example, prediction
    ) == 1.0


def test_dspy_metric_incorrect():

    example = SimpleNamespace(
        domain="management",
        answer="Plan"
    )

    prediction = SimpleNamespace(
        answer="Check"
    )

    assert pedagogical_metric(
        example, prediction
    ) == 0.0


def test_missing_prediction():

    example = SimpleNamespace(
        domain="python",
        answer="5"
    )

    prediction = SimpleNamespace()

    assert pedagogical_metric(
        example, prediction
    ) == 0.0


def test_empty_reference():

    assert answer_score(
        "management", "", ""
    ) == 0.0


def test_oversized_prediction():

    assert answer_score(
        "management", "Plan", "x" * 501
    ) == 0.0
