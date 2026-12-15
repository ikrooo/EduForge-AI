import pytest

from tools.math_schemas import MathTask
from tools.math_executor import execute_math_task


@pytest.mark.parametrize(
    "data,expected",
    [
        (
            {
                "operation": "calculate",
                "expression": "2+3*4"
            },
            "14"
        ),
        (
            {
                "operation": "calculate",
                "expression": "1/3+1/6"
            },
            "1/2"
        ),
        (
            {
                "operation": "simplify",
                "expression": "2*x+3*x"
            },
            "5*x"
        ),
        (
            {
                "operation": "solve",
                "expression": "2*x+4=10"
            },
            "{3}"
        ),
        (
            {
                "operation": "solve",
                "expression": "x^2-9=0"
            },
            "{-3, 3}"
        ),
        (
            {
                "operation": "solve",
                "expression": "y^2=4",
                "variable": "y"
            },
            "{-2, 2}"
        ),
        (
            {
                "operation": "differentiate",
                "expression": "x^3"
            },
            "3*x**2"
        ),
        (
            {
                "operation": "differentiate",
                "expression": "sin(x)"
            },
            "cos(x)"
        ),
        (
            {
                "operation": "differentiate",
                "expression": "y^2",
                "variable": "y"
            },
            "2*y"
        ),
        (
            {
                "operation": "integrate",
                "expression": "2*x"
            },
            "C + x**2"
        ),
        (
            {
                "operation": "definite_integral",
                "expression": "2*x",
                "lower": "0",
                "upper": "2"
            },
            "4"
        ),
        (
            {
                "operation": "definite_integral",
                "expression": "x^2",
                "lower": "0",
                "upper": "3"
            },
            "9"
        )
    ]
)
def test_successful_operations(data, expected):

    task = MathTask.model_validate(data)

    result = execute_math_task(task)

    assert result.status == "success", result
    assert result.result == expected


@pytest.mark.parametrize(
    "operation,expression,expected_status",
    [
        ("calculate", "1/0", "invalid"),
        ("calculate", "unknown", "invalid"),
        ("calculate", "2**10000000", "invalid"),
        ("solve", "x^5=32", "not_verifiable"),
        ("solve", "x/x=1", "not_verifiable"),
        ("differentiate", "sqrt(x)", "not_verifiable"),
        ("integrate", "sin(x)", "not_verifiable")
    ]
)
def test_invalid_or_restricted_operations(
    operation,
    expression,
    expected_status
):

    task = MathTask(
        operation=operation,
        expression=expression
    )

    result = execute_math_task(task)

    assert result.status == expected_status


def test_original_task_preserved():

    task = MathTask(
        operation="calculate",
        expression="2+2"
    )

    before = task.model_dump()

    execute_math_task(task)

    assert task.model_dump() == before


def test_unsupported_input():

    with pytest.raises(TypeError):

        execute_math_task({})
