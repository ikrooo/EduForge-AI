import ast

from dataclasses import dataclass

from tools.math_parser import normalize_expression


@dataclass(frozen=True)
class DomainCheck:

    allowed: bool
    explanation: str


ALLOWED_VARIABLES = {
    "x", "y", "z", "t", "C"
}

ALLOWED_CONSTANTS = {
    "pi", "E"
}

ALLOWED_FUNCTIONS = {
    "sin", "cos", "exp"
}


def check_math_domain(expression: str) -> DomainCheck:

    def reject(message):

        return DomainCheck(
            allowed=False,
            explanation=message
        )

    if not isinstance(expression, str):

        return reject("Expression non textuelle.")

    if not expression.strip() or len(expression) > 300:

        return reject("Longueur invalide.")

    normalized = normalize_expression(expression)

    parts = normalized.split("=")

    if len(parts) > 2:

        return reject("Equation invalide.")

    try:

        for part in parts:

            tree = ast.parse(
                part.strip(),
                mode="eval"
            )

            nodes = list(ast.walk(tree))

            if len(nodes) > 80:

                return reject("Expression trop complexe.")

            for node in nodes:

                if isinstance(node, ast.Expression):
                    continue

                if isinstance(node, ast.Constant):

                    if type(node.value) not in (int, float):

                        return reject(
                            "Constante non numerique."
                        )

                    if abs(node.value) > 1000000:

                        return reject(
                            "Constante trop grande."
                        )

                elif isinstance(node, ast.Name):

                    if node.id not in (
                        ALLOWED_VARIABLES
                        | ALLOWED_CONSTANTS
                        | ALLOWED_FUNCTIONS
                    ):

                        return reject(
                            f"Symbole non autorise : {node.id}"
                        )

                elif isinstance(node, ast.BinOp):

                    if not isinstance(
                        node.op,
                        (
                            ast.Add,
                            ast.Sub,
                            ast.Mult,
                            ast.Div,
                            ast.Pow
                        )
                    ):

                        return reject(
                            "Operateur non autorise."
                        )

                    if isinstance(node.op, ast.Div):

                        denominator = node.right

                        if not (
                            isinstance(
                                denominator, ast.Constant
                            )
                            and type(denominator.value)
                            in (int, float)
                            and denominator.value != 0
                        ):

                            return reject(
                                "Denominateur non garanti non nul."
                            )

                    if isinstance(node.op, ast.Pow):

                        exponent = node.right

                        if not (
                            isinstance(exponent, ast.Constant)
                            and type(exponent.value) is int
                            and 0 <= exponent.value <= 10
                        ):

                            return reject(
                                "Exposant hors domaine autorise."
                            )

                        if any(
                            isinstance(child, ast.Pow)
                            for child in ast.walk(node.left)
                        ):

                            return reject(
                                "Puissances imbriquees interdites."
                            )

                elif isinstance(node, ast.Call):

                    if not (
                        isinstance(node.func, ast.Name)
                        and node.func.id in ALLOWED_FUNCTIONS
                        and len(node.args) == 1
                        and not node.keywords
                    ):

                        return reject(
                            "Fonction hors domaine automatique."
                        )

                elif isinstance(node, ast.UnaryOp):

                    if not isinstance(
                        node.op,
                        (ast.UAdd, ast.USub)
                    ):

                        return reject(
                            "Operateur unaire interdit."
                        )

                elif isinstance(
                    node,
                    (
                        ast.operator,
                        ast.unaryop,
                        ast.Load
                    )
                ):
                    continue

                else:

                    return reject(
                        "Structure syntaxique interdite."
                    )

    except (SyntaxError, ValueError, RecursionError):

        return reject("Syntaxe mathematique invalide.")

    return DomainCheck(
        allowed=True,
        explanation=(
            "Expression compatible avec "
            "le domaine automatique restrictif."
        )
    )
