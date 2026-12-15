import json

import pytest

from tools.math_task_extractor import extract_math_task


def make_statement(data):

    return (
        "Traiter l'instruction mathematique suivante.\n\n"
        "```math\n"
        + json.dumps(data)
        + "\n```"
    )


@pytest.mark.parametrize(
    "operation,expression",
    [
        ("calculate", "2+3*4"),
        ("simplify", "(x+1)^2"),
        ("solve", "x^2-9=0"),
        ("differentiate", "x^3"),
        ("integrate", "2*x")
    ]
)
def test_valid_tasks(operation, expression):

    statement = make_statement({
        "operation": operation,
        "expression": expression
    })

    result = extract_math_task(statement)

    assert result.status == "found"
    assert result.task.operation == operation
    assert result.task.expression == expression


def test_definite_integral():

    statement = make_statement({
        "operation": "definite_integral",
        "expression": "2*x",
        "lower": "0",
        "upper": "2"
    })

    result = extract_math_task(statement)

    assert result.status == "found"
    assert result.task.lower == "0"
    assert result.task.upper == "2"


@pytest.mark.parametrize(
    "statement",
    [
        "Expliquer le fonctionnement des variables.",
        "Calculer 2+2.",
        "```python\nprint(2+2)\n```",
        ""
    ]
)
def test_missing_math_block(statement):

    result = extract_math_task(statement)

    assert result.status == "missing"
    assert result.task is None


def test_multiple_blocks():

    block = make_statement({
        "operation": "calculate",
        "expression": "2+2"
    })

    result = extract_math_task(
        block + "\n\n" + block
    )

    assert result.status == "multiple_blocks"
    assert result.task is None


@pytest.mark.parametrize(
    "statement",
    [
        "```math\nJSON invalide\n```",
        "```math\n{} \n```",
        "```math\n",
        make_statement({
            "operation": "unknown",
            "expression": "2+2"
        }),
        make_statement({
            "operation": "solve",
            "expression": "x^2"
        }),
        make_statement({
            "operation": "calculate",
            "expression": "2+2",
            "unexpected": True
        }),
        make_statement({
            "operation": "definite_integral",
            "expression": "2*x"
        })
    ]
)
def test_invalid_blocks(statement):

    result = extract_math_task(statement)

    assert result.status == "invalid"
    assert result.task is None


@pytest.mark.parametrize(
    "expression",
    [
        "x/x",
        "1/0",
        "sqrt(x)",
        "log(x)",
        "x^(-2)",
        "(x^10)^10",
        "eval('2+2')"
    ]
)
def test_restricted_domains(expression):

    statement = make_statement({
        "operation": "calculate",
        "expression": expression
    })

    result = extract_math_task(statement)

    assert result.status == "restricted"
    assert result.task is None


def test_restricted_integral_bounds():

    statement = make_statement({
        "operation": "definite_integral",
        "expression": "2*x",
        "lower": "1/0",
        "upper": "2"
    })

    result = extract_math_task(statement)

    assert result.status == "restricted"


def test_case_insensitive_block():

    statement = (
        "```MATH\n"
        '{"operation":"calculate","expression":"2+2"}'
        "\n```"
    )

    result = extract_math_task(statement)

    assert result.status == "found"


def test_invalid_input():

    result = extract_math_task(None)

    assert result.status == "invalid"


def test_statement_too_long():

    result = extract_math_task("x" * 20001)

    assert result.status == "invalid"


def test_original_statement_preserved():

    statement = make_statement({
        "operation": "calculate",
        "expression": "2+2"
    })

    original = statement

    extract_math_task(statement)

    assert statement == original


def test_incomplete_second_block():

    statement = make_statement({
        "operation": "calculate",
        "expression": "2+2"
    })

    result = extract_math_task(
        statement + "\n\n```math\n"
    )

    assert result.status == "multiple_blocks"
