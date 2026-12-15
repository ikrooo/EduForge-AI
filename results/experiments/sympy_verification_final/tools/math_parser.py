import ast
import re
from dataclasses import dataclass

import sympy as sp


MAX_EXPRESSION_LENGTH = 300
MAX_AST_NODES = 80
MAX_DEPTH = 12
MAX_EXPONENT = 10
MAX_NUMBER = 1000000

SYMBOLS = {
    name: sp.Symbol(name, real=True)
    for name in ("x", "y", "z", "t", "C")
}

CONSTANTS = {
    "pi": sp.pi,
    "E": sp.E
}

FUNCTIONS = {
    "sqrt": sp.sqrt,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "log": sp.log,
    "exp": sp.exp,
    "abs": sp.Abs
}


class MathParseError(ValueError):
    pass


@dataclass(frozen=True)
class MathParseResult:

    valid: bool
    expression: sp.Expr | None = None
    normalized: str = ""
    error: str | None = None


def normalize_expression(text: str) -> str:

    return (
        text.strip()
        .replace("^", "**")
        .replace("×", "*")
        .replace("÷", "/")
        .replace("−", "-")
    )


def build_expression(node, depth=0, source=None):

    if depth > MAX_DEPTH:
        raise MathParseError(
            "Expression trop profonde."
        )

    def child(value):
        return build_expression(value, depth + 1, source)

    # Nombres

    if isinstance(node, ast.Constant):

        value = node.value

        if type(value) not in (int, float):
            raise MathParseError(
                "Constante interdite."
            )

        if abs(value) > MAX_NUMBER:
            raise MathParseError(
                "Nombre trop grand."
            )

        literal = (
            ast.get_source_segment(source, node)
            if source is not None
            else str(value)
        )

        if not literal or not re.fullmatch(
            r"[0-9]+(?:\.[0-9]*)?(?:[eE][+-]?[0-9]+)?"
            r"|\.[0-9]+(?:[eE][+-]?[0-9]+)?",
            literal
        ):
            raise MathParseError("Format numerique interdit.")

        if len(literal) > 50:
            raise MathParseError("Nombre trop complexe.")

        exponent_match = re.search(
            r"[eE]([+-]?[0-9]+)$", literal
        )

        if exponent_match and abs(
            int(exponent_match.group(1))
        ) > 30:
            raise MathParseError("Exposant decimal trop grand.")

        number = sp.Rational(literal)

        if abs(number) > MAX_NUMBER:
            raise MathParseError("Nombre trop grand.")

        return number

    # Variables et constantes

    if isinstance(node, ast.Name):

        if node.id in SYMBOLS:
            return SYMBOLS[node.id]

        if node.id in CONSTANTS:
            return CONSTANTS[node.id]

        raise MathParseError(
            f"Symbole non autorise : {node.id}"
        )

    # Operateurs unaires

    if isinstance(node, ast.UnaryOp):

        value = child(node.operand)

        if isinstance(node.op, ast.UAdd):
            return value

        if isinstance(node.op, ast.USub):
            return -value

        raise MathParseError(
            "Operateur unaire interdit."
        )

    # Operations mathematiques

    if isinstance(node, ast.BinOp):

        left = child(node.left)
        right = child(node.right)

        if isinstance(node.op, ast.Add):
            return left + right

        if isinstance(node.op, ast.Sub):
            return left - right

        if isinstance(node.op, ast.Mult):
            return left * right

        if isinstance(node.op, ast.Div):

            if right == 0:
                raise MathParseError(
                    "Division par zero."
                )

            return left / right

        if isinstance(node.op, ast.Pow):

            if (
                right.is_Rational is not True
                or abs(right) > MAX_EXPONENT
            ):
                raise MathParseError(
                    "Exposant non autorise."
                )

            if right.q > 10:
                raise MathParseError(
                    "Exposant fractionnaire trop complexe."
                )

            return sp.Pow(left, right, evaluate=False)

        raise MathParseError(
            "Operation interdite."
        )

    # Fonctions mathematiques

    if isinstance(node, ast.Call):

        if not isinstance(node.func, ast.Name):
            raise MathParseError(
                "Appel indirect interdit."
            )

        name = node.func.id

        if name not in FUNCTIONS:
            raise MathParseError(
                f"Fonction interdite : {name}"
            )

        if len(node.args) != 1 or node.keywords:
            raise MathParseError(
                "Arguments non autorises."
            )

        argument = child(node.args[0])

        return FUNCTIONS[name](
            argument, evaluate=False
        )

    raise MathParseError(
        f"Construction interdite : {type(node).__name__}"
    )


def parse_math(text: str) -> MathParseResult:

    normalized = ""

    try:

        if not isinstance(text, str):
            raise MathParseError(
                "Expression textuelle attendue."
            )

        if len(text) > MAX_EXPRESSION_LENGTH:
            raise MathParseError(
                "Expression trop longue."
            )

        normalized = normalize_expression(text)

        if not normalized:
            raise MathParseError(
                "Expression vide."
            )

        if not re.fullmatch(
            r"[A-Za-z0-9_+\-*/(). \t]+",
            normalized
        ):
            raise MathParseError(
                "Caractere non autorise."
            )

        tree = ast.parse(
            normalized,
            mode="eval"
        )

        if len(list(ast.walk(tree))) > MAX_AST_NODES:
            raise MathParseError(
                "Expression trop complexe."
            )

        expression = build_expression(tree.body, source=normalized)

        if expression.has(
            sp.zoo, sp.oo, -sp.oo, sp.nan
        ):
            raise MathParseError(
                "Resultat mathematique non fini."
            )

        return MathParseResult(
            valid=True,
            expression=expression,
            normalized=normalized
        )

    except (
        SyntaxError,
        MathParseError,
        ValueError,
        TypeError,
        OverflowError,
        RecursionError
    ) as error:

        return MathParseResult(
            valid=False,
            normalized=normalized,
            error=str(error)
        )
