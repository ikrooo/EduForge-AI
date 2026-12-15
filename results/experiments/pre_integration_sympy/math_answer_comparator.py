from tools.math_schemas import MathTask

from tools.math_engine import (
    MathComparison,
    compare_expressions
)


def compare_solution_sets(
    expected: str,
    proposed: str
) -> MathComparison:

    expected = expected.strip()
    proposed = proposed.strip()

    if expected in ("Reals", "EmptySet"):

        if expected == proposed:

            return MathComparison(
                status="equivalent",
                equivalent=True,
                explanation="Ensembles identiques."
            )

        return MathComparison(
            status="not_verifiable",
            explanation="Ensemble special a verifier."
        )

    def extract_values(text):

        if text.startswith("{") and text.endswith("}"):

            values = text[1:-1].split(",")

            return [
                value.strip()
                for value in values
                if value.strip()
            ]

        return None

    left = extract_values(expected)
    right = extract_values(proposed)

    if left is None or right is None:

        return MathComparison(
            status="not_verifiable",
            explanation="Format d'ensemble non reconnu."
        )

    if not left or not right:

        return MathComparison(
            status="not_verifiable",
            explanation="Ensemble vide ou format incomplet."
        )

    if len(left) > 4 or len(right) > 4:

        return MathComparison(
            status="not_verifiable",
            explanation="Trop de solutions a comparer."
        )

    comparisons = [
        [
            compare_expressions(a, b)
            for b in right
        ]
        for a in left
    ]

    if any(
        result.status not in ("equivalent", "different")
        for row in comparisons
        for result in row
    ):

        return MathComparison(
            status="not_verifiable",
            explanation="Comparaison des solutions incertaine."
        )

    left_covered = all(
        any(result.equivalent is True for result in row)
        for row in comparisons
    )

    right_covered = all(
        any(
            comparisons[i][j].equivalent is True
            for i in range(len(left))
        )
        for j in range(len(right))
    )

    equivalent = left_covered and right_covered

    return MathComparison(
        status="equivalent" if equivalent else "different",
        equivalent=equivalent,
        explanation=(
            "Ensembles de solutions equivalents."
            if equivalent
            else "Ensembles de solutions differents."
        )
    )


def compare_math_answer(
    task: MathTask,
    expected: str,
    proposed: str
) -> MathComparison:

    if task.operation == "solve":

        return compare_solution_sets(
            expected,
            proposed
        )

    if task.operation == "integrate":

        # Comparaison conservative des primitives.
        # La verification des constantes arbitraires
        # sera completee ulterieurement.

        return compare_expressions(
            expected,
            proposed
        )

    return compare_expressions(
        expected,
        proposed
    )
