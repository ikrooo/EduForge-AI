import sympy as sp

from tools.math_parser import (
    parse_math,
    SYMBOLS
)

from tools.math_engine import MathResult


MAX_POLYNOMIAL_DEGREE = 4


def solve_equation(
    equation: str,
    variable: str = "x"
) -> MathResult:

    if variable not in ("x", "y", "z", "t"):
        return MathResult(
            status="invalid",
            explanation="Variable non autorisee."
        )

    if not isinstance(equation, str):
        return MathResult(
            status="invalid",
            explanation="Equation textuelle attendue."
        )

    if equation.count("=") != 1:
        return MathResult(
            status="invalid",
            explanation="Une egalite unique est necessaire."
        )

    left_text, right_text = equation.split("=")

    left = parse_math(left_text)
    right = parse_math(right_text)

    if not left.valid or not right.valid:
        return MathResult(
            status="invalid",
            explanation=left.error or right.error
        )

    symbol = SYMBOLS[variable]

    # Limitation aux equations polynomiales simples.

    restricted = ("/", "sqrt", "log", "tan", "**-")

    if any(
        marker in equation.replace(" ", "").replace("^", "**")
        for marker in restricted
    ):
        return MathResult(
            status="not_verifiable",
            explanation="Restrictions possibles du domaine."
        )

    try:

        expression = sp.expand(
            left.expression - right.expression
        )

        if expression.free_symbols - {symbol}:

            return MathResult(
                status="not_verifiable",
                explanation="Equation a plusieurs variables."
            )

        if expression == 0:

            return MathResult(
                status="success",
                result="Reals",
                explanation="Identite vraie pour tout reel."
            )

        if not expression.is_polynomial(symbol):

            return MathResult(
                status="not_verifiable",
                explanation="Equation non polynomiale."
            )

        polynomial = sp.Poly(expression, symbol)

        if polynomial.degree() > MAX_POLYNOMIAL_DEGREE:

            return MathResult(
                status="not_verifiable",
                explanation="Degre polynomial trop eleve."
            )

        solutions = sp.solveset(
            expression,
            symbol,
            domain=sp.S.Reals
        )

        if not (
            solutions == sp.S.EmptySet
            or isinstance(solutions, sp.FiniteSet)
        ):
            return MathResult(
                status="not_verifiable",
                explanation="Ensemble de solutions non pris en charge."
            )

        return MathResult(
            status="success",
            result=str(solutions),
            explanation="Solutions calculees dans R."
        )

    except Exception as error:

        return MathResult(
            status="error",
            explanation=str(error)
        )


def differentiate_expression(
    expression: str,
    variable: str = "x"
) -> MathResult:

    if variable not in ("x", "y", "z", "t"):
        return MathResult(
            status="invalid",
            explanation="Variable non autorisee."
        )

    parsed = parse_math(expression)

    if not parsed.valid:
        return MathResult(
            status="invalid",
            explanation=parsed.error
        )

    restricted = (
        "/", "sqrt", "log", "tan", "abs", "**-"
    )

    if any(
        marker in parsed.normalized.replace(" ", "")
        for marker in restricted
    ):
        return MathResult(
            status="not_verifiable",
            explanation="Domaine de derivation a verifier."
        )

    try:

        result = sp.simplify(
            sp.diff(
                parsed.expression,
                SYMBOLS[variable]
            )
        )

        return MathResult(
            status="success",
            result=str(result),
            explanation="Derivee symbolique calculee."
        )

    except Exception as error:

        return MathResult(
            status="error",
            explanation=str(error)
        )


def integrate_expression(
    expression: str,
    variable: str = "x",
    lower: str | None = None,
    upper: str | None = None
) -> MathResult:

    if variable not in ("x", "y", "z", "t"):
        return MathResult(
            status="invalid",
            explanation="Variable non autorisee."
        )

    parsed = parse_math(expression)

    if not parsed.valid:
        return MathResult(
            status="invalid",
            explanation=parsed.error
        )

    symbol = SYMBOLS[variable]

    if (lower is None) != (upper is None):
        return MathResult(
            status="invalid",
            explanation="Deux bornes sont necessaires."
        )

    # Eviter les expressions dont la simplification
    # pourrait masquer des restrictions de domaine.

    restricted = (
        "/", "sqrt", "log", "tan", "abs", "**-"
    )

    if any(
        marker in parsed.normalized.replace(" ", "")
        for marker in restricted
    ):
        return MathResult(
            status="not_verifiable",
            explanation="Domaine d'integration a verifier."
        )

    try:

        if parsed.expression.free_symbols - {symbol}:

            return MathResult(
                status="not_verifiable",
                explanation="Parametres symboliques non pris en charge."
            )

        if not parsed.expression.is_polynomial(symbol):

            return MathResult(
                status="not_verifiable",
                explanation="Integration limitee aux polynomes."
            )

        if parsed.expression != 0:

            polynomial = sp.Poly(
                parsed.expression,
                symbol
            )

            if polynomial.degree() > MAX_POLYNOMIAL_DEGREE:

                return MathResult(
                    status="not_verifiable",
                    explanation="Degre polynomial trop eleve."
                )

        # Integrale indefinie

        if lower is None:

            primitive = sp.integrate(
                parsed.expression,
                symbol
            )

            result = primitive + SYMBOLS["C"]

            return MathResult(
                status="success",
                result=str(result),
                explanation="Primitive avec constante C."
            )

        # Integrale definie

        a = parse_math(lower)
        b = parse_math(upper)

        if not a.valid or not b.valid:

            return MathResult(
                status="invalid",
                explanation="Bornes invalides."
            )

        bounds = [
            sp.simplify(a.expression),
            sp.simplify(b.expression)
        ]

        if any(
            value.free_symbols
            or value.is_real is not True
            or value.is_finite is not True
            for value in bounds
        ):

            return MathResult(
                status="not_verifiable",
                explanation="Bornes reelles finies attendues."
            )

        result = sp.integrate(
            parsed.expression,
            (symbol, bounds[0], bounds[1])
        )

        return MathResult(
            status="success",
            result=str(result),
            explanation="Integrale definie calculee."
        )

    except Exception as error:

        return MathResult(
            status="error",
            explanation=str(error)
        )
