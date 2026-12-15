import pytest
import sympy as sp

from tools.math_parser import parse_math
from tools.math_schemas import MathTask
from tools.math_response_guard import check_math_response


@pytest.mark.parametrize(
    "operation,answer",
    [
        ("calculate", "14"),
        ("calculate", "1/2"),
        ("calculate", "0.5"),
        ("calculate", "2*pi"),
        ("simplify", "x^2+2*x+1"),
        ("solve", "{-3,3}"),
        ("solve", "{1/2}"),
        ("solve", "EmptySet"),
        ("solve", "Reals"),
        ("differentiate", "3*x^2"),
        ("differentiate", "cos(x)"),
        ("integrate", "x^2+C"),
        ("definite_integral", "4")
    ]
)
def test_valid_responses(operation, answer):

    task = make_task(operation)

    result = check_math_response(task, answer)

    assert result.allowed, result.explanation


def make_task(operation):

    if operation == "solve":

        return MathTask(
            operation=operation,
            expression="x^2-9=0"
        )

    if operation == "definite_integral":

        return MathTask(
            operation=operation,
            expression="2*x",
            lower="0",
            upper="2"
        )

    return MathTask(
        operation=operation,
        expression="2*x"
    )


@pytest.mark.parametrize(
    "operation,answer",
    [
        ("calculate", "x+2"),
        ("calculate", "1/0"),
        ("calculate", "inconnu"),
        ("calculate", ""),
        ("calculate", "x" * 1201),
        ("solve", "{3,}"),
        ("solve", "{x}"),
        ("solve", "{}"),
        ("solve", "3"),
        ("solve", "{1,2,3,4,5}"),
        ("differentiate", "x/x"),
        ("differentiate", "2*y"),
        ("differentiate", "sqrt(x)"),
        ("differentiate", "x^(-2)"),
        ("integrate", "x^2+y"),
        ("calculate", "eval('2+2')"),
        ("calculate", "x=2")
    ]
)
def test_restricted_responses(operation, answer):

    task = make_task(operation)

    result = check_math_response(task, answer)

    assert not result.allowed


@pytest.mark.parametrize(
    "expression,expected",
    [
        ("0.1+0.2", sp.Rational(3, 10)),
        (
            "0.10000000000000001",
            sp.Rational(
                10000000000000001,
                100000000000000000
            )
        ),
        ("1e-20", sp.Rational(1, 10**20)),
        ("0.5", sp.Rational(1, 2))
    ]
)
def test_exact_decimal_precision(expression, expected):

    result = parse_math(expression)

    assert result.valid, result.error

    assert result.expression == expected


@pytest.mark.parametrize(
    "expression",
    [
        "1e-1000000",
        "1e1000000",
        "0x10",
        "0b1010"
    ]
)
def test_restricted_numeric_formats(expression):

    result = parse_math(expression)

    assert not result.valid


def test_invalid_response_type():

    task = make_task("calculate")

    assert not check_math_response(
        task, None
    ).allowed
