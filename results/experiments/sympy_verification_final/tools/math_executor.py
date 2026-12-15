from tools.math_schemas import MathTask

from tools.math_engine import (
    MathResult,
    calculate_expression
)

from tools.math_operations import (
    solve_equation,
    differentiate_expression,
    integrate_expression
)


def execute_math_task(task: MathTask) -> MathResult:

    if not isinstance(task, MathTask):

        raise TypeError(
            "Une instruction MathTask est attendue."
        )

    operation = task.operation

    if operation in ("calculate", "simplify"):

        return calculate_expression(
            task.expression
        )

    if operation == "solve":

        return solve_equation(
            equation=task.expression,
            variable=task.variable
        )

    if operation == "differentiate":

        return differentiate_expression(
            expression=task.expression,
            variable=task.variable
        )

    if operation == "integrate":

        return integrate_expression(
            expression=task.expression,
            variable=task.variable
        )

    if operation == "definite_integral":

        return integrate_expression(
            expression=task.expression,
            variable=task.variable,
            lower=task.lower,
            upper=task.upper
        )

    return MathResult(
        status="invalid",
        explanation="Operation non prise en charge."
    )
