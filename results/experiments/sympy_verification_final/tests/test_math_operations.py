import pytest

from tools.math_operations import (
    solve_equation,
    differentiate_expression,
    integrate_expression
)


# ==========================================
# EQUATIONS
# ==========================================

@pytest.mark.parametrize(
    "equation,expected",
    [
        ("2*x+4=10", "{3}"),
        ("x^2-9=0", "{-3, 3}"),
        ("x^2+1=0", "EmptySet"),
        ("x=x", "Reals"),
        ("2=5", "EmptySet"),
        ("x^2-4*x+4=0", "{2}"),
        ("x^3=8", "{2}"),
        ("x^4=16", "{-2, 2}")
    ]
)
def test_equation(equation, expected):

    result = solve_equation(equation)

    assert result.status == "success", result
    assert result.result == expected


@pytest.mark.parametrize(
    "equation",
    [
        "2*x+4",
        "x=2=3",
        "x=1/0",
        ""
    ]
)
def test_invalid_equation(equation):

    result = solve_equation(equation)

    assert result.status == "invalid"


@pytest.mark.parametrize(
    "equation",
    [
        "x^5=32",
        "x+y=3",
        "sin(x)=0",
        "x/x=1"
    ]
)
def test_restricted_equation(equation):

    result = solve_equation(equation)

    assert result.status == "not_verifiable"


# ==========================================
# DERIVATION
# ==========================================

@pytest.mark.parametrize(
    "expression,expected",
    [
        ("x^3", "3*x**2"),
        ("2*x+4", "2"),
        ("5", "0"),
        ("sin(x)", "cos(x)"),
        ("cos(x)", "-sin(x)"),
        ("exp(x)", "exp(x)"),
        ("x^2+3*x+1", "2*x + 3")
    ]
)
def test_derivative(expression, expected):

    result = differentiate_expression(expression)

    assert result.status == "success", result
    assert result.result == expected


def test_invalid_derivative():

    assert differentiate_expression(
        "1/0"
    ).status == "invalid"


def test_restricted_derivative():

    assert differentiate_expression(
        "sqrt(x)"
    ).status == "not_verifiable"


# ==========================================
# INTEGRATION
# ==========================================

@pytest.mark.parametrize(
    "expression,expected",
    [
        ("2*x", "C + x**2"),
        ("3*x^2", "C + x**3"),
        ("5", "C + 5*x"),
        ("0", "C")
    ]
)
def test_indefinite_integral(expression, expected):

    result = integrate_expression(expression)

    assert result.status == "success", result
    assert result.result == expected


@pytest.mark.parametrize(
    "expression,lower,upper,expected",
    [
        ("2*x", "0", "2", "4"),
        ("x^2", "0", "3", "9"),
        ("5", "0", "2", "10"),
        ("2*x", "2", "0", "-4")
    ]
)
def test_definite_integral(
    expression, lower, upper, expected
):

    result = integrate_expression(
        expression,
        lower=lower,
        upper=upper
    )

    assert result.status == "success", result
    assert result.result == expected


def test_missing_bound():

    result = integrate_expression(
        "2*x",
        lower="0"
    )

    assert result.status == "invalid"


def test_invalid_bound():

    result = integrate_expression(
        "2*x",
        lower="1/0",
        upper="2"
    )

    assert result.status == "invalid"


def test_symbolic_bound():

    result = integrate_expression(
        "2*x",
        lower="0",
        upper="y"
    )

    assert result.status == "not_verifiable"


def test_restricted_integral():

    assert integrate_expression(
        "sin(x)"
    ).status == "not_verifiable"


def test_high_degree_integral():

    assert integrate_expression(
        "x^5"
    ).status == "not_verifiable"


def test_invalid_variable():

    assert solve_equation(
        "x=2", variable="unknown"
    ).status == "invalid"
