import pytest

from tools.math_engine import (
    calculate_expression,
    compare_expressions
)


@pytest.mark.parametrize(
    "expression,expected",
    [
        ("2+3*4", "14"),
        ("1/3+1/6", "1/2"),
        ("0.1+0.2", "3/10"),
        ("sqrt(16)", "4"),
        ("sin(pi/2)", "1"),
        ("cos(0)", "1"),
        ("log(E)", "1"),
        ("2^3", "8")
    ]
)
def test_calculation(expression, expected):

    result = calculate_expression(expression)

    assert result.status == "success"
    assert result.result == expected


@pytest.mark.parametrize(
    "expected,proposed",
    [
        ("1/2", "0.5"),
        ("2*(x+1)", "2*x+2"),
        ("(x+1)^2", "x^2+2*x+1"),
        ("sqrt(16)", "4"),
        ("sin(x)^2+cos(x)^2", "1"),
        ("3*x+2*x", "5*x"),
        ("0.1+0.2", "0.3"),
        ("2^3", "8")
    ]
)
def test_equivalent(expected, proposed):

    result = compare_expressions(
        expected, proposed
    )

    assert result.status == "equivalent"
    assert result.equivalent is True
    assert result.difference == "0"


@pytest.mark.parametrize(
    "expected,proposed",
    [
        ("30", "35"),
        ("1/2", "1/3"),
        ("x^2", "2*x"),
        ("2*x+1", "2*x+2"),
        ("x+y", "x-y")
    ]
)
def test_different(expected, proposed):

    result = compare_expressions(
        expected, proposed
    )

    assert result.status == "different"
    assert result.equivalent is False


@pytest.mark.parametrize(
    "expression",
    [
        "1/0",
        "2**10000000",
        "unknown",
        ""
    ]
)
def test_invalid_calculation(expression):

    result = calculate_expression(expression)

    assert result.status == "invalid"


def test_invalid_comparison():

    result = compare_expressions(
        "1/0", "10"
    )

    assert result.status == "invalid"
    assert result.equivalent is None


@pytest.mark.parametrize(
    "expected,proposed",
    [
        ("x/x", "1"),
        ("(x^2-1)/(x-1)", "x+1"),
        ("sqrt(x^2)", "x"),
        ("log(x)", "log(x)")
    ]
)
def test_domain_restrictions(expected, proposed):

    result = compare_expressions(
        expected, proposed
    )

    assert result.status == "not_verifiable"
    assert result.equivalent is None
