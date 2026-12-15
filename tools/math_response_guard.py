import ast

from tools.math_domain_guard import (
    DomainCheck,
    check_math_domain
)

from tools.math_parser import normalize_expression
from tools.math_schemas import MathTask


def check_math_response(
    task: MathTask,
    answer: str
) -> DomainCheck:

    def reject(message):

        return DomainCheck(
            allowed=False,
            explanation=message
        )

    if not isinstance(answer, str):

        return reject("Reponse non textuelle.")

    answer = answer.strip()

    if not answer or len(answer) > 1200:

        return reject("Longueur de reponse invalide.")

    if task.operation == "solve":

        if answer in ("Reals", "EmptySet"):

            return DomainCheck(
                allowed=True,
                explanation="Ensemble special reconnu."
            )

        if not (
            answer.startswith("{")
            and answer.endswith("}")
        ):

            return reject(
                "Format d'ensemble non reconnu."
            )

        expressions = [
            value.strip()
            for value in answer[1:-1].split(",")
        ]

        if not 1 <= len(expressions) <= 4:

            return reject(
                "Nombre de solutions hors limites."
            )

        if not all(expressions):

            return reject("Ensemble mal forme.")

        allowed_symbols = set()

    else:

        expressions = [answer]

        if task.operation in (
            "calculate",
            "definite_integral"
        ):

            allowed_symbols = set()

        elif task.operation == "simplify":

            allowed_symbols = {
                "x", "y", "z", "t"
            }

        elif task.operation == "integrate":

            allowed_symbols = {
                task.variable, "C"
            }

        else:

            allowed_symbols = {
                task.variable
            }

    for expression in expressions:

        if "=" in expression:

            return reject(
                "Egalite interdite dans une reponse."
            )

        domain = check_math_domain(expression)

        if not domain.allowed:

            return domain

        try:

            tree = ast.parse(
                normalize_expression(expression),
                mode="eval"
            )

        except SyntaxError:

            return reject("Syntaxe invalide.")

        variables = {
            node.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Name)
            and node.id in {
                "x", "y", "z", "t", "C"
            }
        }

        if not variables <= allowed_symbols:

            return reject(
                "Variables incompatibles avec l'operation."
            )

    return DomainCheck(
        allowed=True,
        explanation=(
            "Reponse compatible avec le domaine "
            "mathematique automatique."
        )
    )
