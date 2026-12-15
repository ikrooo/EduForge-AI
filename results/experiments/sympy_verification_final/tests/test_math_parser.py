import pytest
import sympy as sp

from tools.math_parser import parse_math


x = sp.Symbol("x", real=True)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("2 + 3 * 4", 14),
        ("1/3 + 1/6", sp.Rational(1, 2)),
        ("0.5", sp.Rational(1, 2)),
        ("2*x + 3*x", 5*x),
        ("x^2", x**2),
        ("2^3", 8),
        ("sqrt(16)", 4),
        ("sin(pi/2)", 1),
        ("cos(0)", 1),
        ("log(E)", 1),
        ("exp(0)", 1),
        ("abs(-5)", 5),
        ("-x", -x),
        ("+3", 3),
        ("2 × 3", 6),
        ("8 ÷ 2", 4),
        ("5 − 2", 3),
        ("(x + 1)^2", (x+1)**2)
    ]
)
def test_valid_expressions(text, expected):

    result = parse_math(text)

    assert result.valid, result.error

    assert sp.simplify(
        result.expression - expected
    ) == 0


@pytest.mark.parametrize(
    "text",
    [
        "",
        "2x",
        "unknown",
        "foo(x)",
        "open('file.txt')",
        "eval('2+2')",
        "__import__('os')",
        "x.__class__",
        "lambda: 1",
        "[1, 2, 3]",
        "True",
        "2**10000000",
        "2**x",
        "1000000000000",
        "1/0",
        "2//3",
        "5%2",
        "sin(x, y)",
        "sin(x=1)",
        "print(2)",
        "2+(",
        "x" * 301
    ]
)
def test_invalid_expressions(text):

    result = parse_math(text)

    assert result.valid is False
    assert result.expression is None
    assert result.error


def test_exact_decimal():

    result = parse_math("0.1 + 0.2")

    assert result.valid

    assert result.expression == sp.Rational(3, 10)


def test_input_preserved():

    text = "2 × 3"

    result = parse_math(text)

    assert text == "2 × 3"
    assert result.normalized == "2 * 3"
