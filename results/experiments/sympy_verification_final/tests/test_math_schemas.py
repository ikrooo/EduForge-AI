import pytest

from pydantic import ValidationError

from tools.math_schemas import MathTask


@pytest.mark.parametrize(
    "operation,expression",
    [
        ("calculate", "2+3*4"),
        ("simplify", "2*x+3*x"),
        ("solve", "2*x+4=10"),
        ("differentiate", "x^3"),
        ("integrate", "2*x")
    ]
)
def test_valid_tasks(operation, expression):

    task = MathTask(
        operation=operation,
        expression=expression
    )

    assert task.operation == operation
    assert task.expression == expression


def test_definite_integral():

    task = MathTask(
        operation="definite_integral",
        expression="2*x",
        lower="0",
        upper="2"
    )

    assert task.lower == "0"
    assert task.upper == "2"


@pytest.mark.parametrize(
    "data",
    [
        {
            "operation": "unknown",
            "expression": "2+2"
        },
        {
            "operation": "calculate",
            "expression": ""
        },
        {
            "operation": "calculate",
            "expression": "   "
        },
        {
            "operation": "calculate",
            "expression": "x" * 301
        },
        {
            "operation": "solve",
            "expression": "2*x+4"
        },
        {
            "operation": "solve",
            "expression": "x=2=3"
        },
        {
            "operation": "differentiate",
            "expression": "x^2",
            "variable": "unknown"
        },
        {
            "operation": "definite_integral",
            "expression": "2*x"
        },
        {
            "operation": "definite_integral",
            "expression": "2*x",
            "lower": "0"
        },
        {
            "operation": "definite_integral",
            "expression": "2*x",
            "lower": "",
            "upper": "2"
        },
        {
            "operation": "calculate",
            "expression": "2+2",
            "lower": "0"
        },
        {
            "operation": "differentiate",
            "expression": "x=2"
        },
        {
            "operation": "calculate",
            "expression": "2+2",
            "unexpected": True
        }
    ]
)
def test_invalid_tasks(data):

    with pytest.raises(ValidationError):

        MathTask.model_validate(data)


def test_serialization():

    original = MathTask(
        operation="solve",
        expression="x^2-9=0"
    )

    restored = MathTask.model_validate_json(
        original.model_dump_json()
    )

    assert restored == original


def test_immutable_task():

    task = MathTask(
        operation="calculate",
        expression="2+2"
    )

    with pytest.raises(ValidationError):

        task.expression = "5+5"
