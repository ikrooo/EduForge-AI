import pytest

from tools.math_schemas import MathTask
from tools.math_isolation import execute_math_isolated


@pytest.mark.parametrize(
    "operation,expression,expected",
    [
        ("calculate", "2+3*4", "14"),
        ("calculate", "1/3+1/6", "1/2"),
        ("simplify", "2*x+3*x", "5*x"),
        ("solve", "x^2-9=0", "{-3, 3}"),
        ("differentiate", "x^3", "3*x**2"),
        ("integrate", "2*x", "C + x**2")
    ]
)
def test_isolated_operations(
    operation, expression, expected
):

    task = MathTask(
        operation=operation,
        expression=expression
    )

    report = execute_math_isolated(task)

    assert report.status == "success", report
    assert report.resource_limits_applied
    assert report.result.status == "success"
    assert report.result.result == expected


@pytest.mark.parametrize(
    "expression",
    [
        "1/0",
        "2**10000000",
        "unknown",
        "eval('2+2')",
        "x.__class__"
    ]
)
def test_invalid_expressions(expression):

    task = MathTask(
        operation="calculate",
        expression=expression
    )

    report = execute_math_isolated(task)

    assert report.status == "success", report
    assert report.result.status == "invalid"


def test_restricted_domain():

    task = MathTask(
        operation="solve",
        expression="x/x=1"
    )

    report = execute_math_isolated(task)

    assert report.status == "success"
    assert report.result.status == "not_verifiable"


def test_timeout():

    task = MathTask(
        operation="calculate",
        expression="2+2"
    )

    report = execute_math_isolated(
        task,
        timeout_seconds=0.001
    )

    assert report.status == "timeout"
    assert report.result is None


@pytest.mark.parametrize(
    "timeout",
    [0, -1, 11]
)
def test_invalid_timeout(timeout):

    task = MathTask(
        operation="calculate",
        expression="2+2"
    )

    with pytest.raises(ValueError):

        execute_math_isolated(
            task,
            timeout_seconds=timeout
        )


def test_original_task_preserved():

    task = MathTask(
        operation="calculate",
        expression="2+2"
    )

    before = task.model_dump()

    execute_math_isolated(task)

    assert task.model_dump() == before


def test_unsupported_input():

    with pytest.raises(TypeError):

        execute_math_isolated({})
