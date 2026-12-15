import pytest

from tools.math_domain_guard import check_math_domain


@pytest.mark.parametrize(
    "expression",
    [
        "2+3*4",
        "1/2",
        "1/3+1/6",
        "0.1+0.2",
        "2*x+3*x",
        "(x+1)^2",
        "x^3",
        "x^2-9=0",
        "x=x",
        "sin(x)",
        "cos(x)",
        "exp(x)",
        "x^2+C",
        "-3*x",
        "2*pi"
    ]
)
def test_allowed_expressions(expression):

    result = check_math_domain(expression)

    assert result.allowed, result.explanation


@pytest.mark.parametrize(
    "expression",
    [
        "x/x",
        "1/0",
        "1/(x+1)",
        "sqrt(x)",
        "sqrt(x^2)",
        "log(x)",
        "tan(x)",
        "x^(-2)",
        "x^(1/2)",
        "x^11",
        "(x^10)^10",
        "((2^10)^10)^10",
        "2**10000000",
        "unknown",
        "x.__class__",
        "eval('2+2')",
        "x[0]",
        "[1,2,3]",
        "x=2=3",
        "",
        "1000001",
        "x" * 301
    ]
)
def test_restricted_expressions(expression):

    result = check_math_domain(expression)

    assert not result.allowed, result.explanation


def test_invalid_input():

    assert not check_math_domain(None).allowed


def test_result_explanation():

    result = check_math_domain("x/x")

    assert result.explanation
    assert not result.allowed
