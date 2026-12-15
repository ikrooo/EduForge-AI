from dataclasses import dataclass

import sympy as sp

from tools.math_parser import parse_math


@dataclass(frozen=True)
class MathResult:

    status: str
    result: str | None = None
    explanation: str = ""


@dataclass(frozen=True)
class MathComparison:

    status: str
    equivalent: bool | None = None
    difference: str | None = None
    explanation: str = ""


def calculate_expression(text: str) -> MathResult:

    parsed = parse_math(text)

    if not parsed.valid:
        return MathResult(
            status="invalid",
            explanation=parsed.error or "Expression invalide."
        )

    try:

        result = sp.simplify(parsed.expression)

        if result.has(sp.zoo, sp.oo, -sp.oo, sp.nan):

            return MathResult(
                status="invalid",
                explanation="Resultat non fini."
            )

        if result.is_real is False:

            return MathResult(
                status="not_verifiable",
                explanation="Resultat hors du domaine reel."
            )

        return MathResult(
            status="success",
            result=str(result),
            explanation="Calcul symbolique effectue."
        )

    except Exception as error:

        return MathResult(
            status="error",
            explanation=str(error)
        )


def compare_expressions(
    expected: str,
    proposed: str
) -> MathComparison:

    left = parse_math(expected)
    right = parse_math(proposed)

    if not left.valid or not right.valid:

        return MathComparison(
            status="invalid",
            explanation=(
                left.error or right.error
                or "Expression invalide."
            )
        )

    # Politique conservative :
    # Les divisions symboliques et certaines fonctions
    # peuvent introduire des restrictions de domaine.

    restricted = (
        "/", "sqrt(", "log(", "tan(", "**-",
        "** -", "**(", "^-"
    )

    texts = [
        left.normalized.replace(" ", ""),
        right.normalized.replace(" ", "")
    ]

    has_variables = bool(
        left.expression.free_symbols
        or right.expression.free_symbols
    )

    # Recherche egalement dans le texte original,
    # car SymPy peut simplifier x/x en 1.

    import re

    has_variables = has_variables or any(
        re.search(r"\b(?:x|y|z|t|C)\b", text)
        for text in texts
    )

    if has_variables and any(
        marker in text
        for marker in restricted
        for text in texts
    ):

        return MathComparison(
            status="not_verifiable",
            explanation=(
                "Restrictions possibles du domaine. "
                "Verification complementaire necessaire."
            )
        )

    try:

        a = sp.simplify(left.expression)
        b = sp.simplify(right.expression)

        if any(
            expr.has(sp.zoo, sp.oo, -sp.oo, sp.nan)
            or expr.is_real is False
            for expr in (a, b)
        ):

            return MathComparison(
                status="not_verifiable",
                explanation="Domaine mathematique non valide."
            )

        difference = sp.simplify(a - b)

        if difference == 0:

            return MathComparison(
                status="equivalent",
                equivalent=True,
                difference="0",
                explanation=(
                    "La difference symbolique est nulle."
                )
            )

        # Une constante non nulle prouve la difference.

        if (
            not difference.free_symbols
            and difference.is_zero is False
        ):

            return MathComparison(
                status="different",
                equivalent=False,
                difference=str(difference),
                explanation="Difference constante non nulle."
            )

        # Un polynome non nul constitue aussi une preuve.

        if difference.free_symbols:

            symbols = sorted(
                difference.free_symbols,
                key=str
            )

            if difference.is_polynomial(*symbols):

                polynomial = sp.Poly(
                    difference, *symbols
                )

                if not polynomial.is_zero:

                    return MathComparison(
                        status="different",
                        equivalent=False,
                        difference=str(difference),
                        explanation="Difference polynomiale non nulle."
                    )

        return MathComparison(
            status="not_verifiable",
            difference=str(difference),
            explanation=(
                "Equivalence non demontree."
            )
        )

    except Exception as error:

        return MathComparison(
            status="error",
            explanation=str(error)
        )
