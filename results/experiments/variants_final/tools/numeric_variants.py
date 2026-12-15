import hashlib
import itertools
import json
import random

from dataclasses import dataclass, asdict

from tools.math_schemas import MathTask
from tools.math_domain_guard import check_math_domain
from tools.math_isolation import execute_math_isolated


@dataclass(frozen=True)
class NumericTemplate:

    template_id: str
    domain: str
    concept: str
    statement: str
    expression: str
    explanation: str
    parameters: tuple
    bloom_level: str = "Appliquer"
    difficulty: str = "Intermédiaire"


TEMPLATES = {
    "linear_equation": NumericTemplate(
        template_id="linear_equation",
        domain="mathematiques",
        concept="Equation du premier degre",
        statement=(
            "Resoudre l'equation {a}*x + {b} = {c}. "
            "Donner la valeur de x."
        ),
        expression="({c}-{b})/{a}",
        explanation="Isoler x : x = ({c}-{b})/{a}.",
        parameters=(
            ("a", (2, 3, 4, 5)),
            ("b", (2, 4, 6, 8)),
            ("c", (12, 24, 36, 48))
        )
    ),

    "ohm_law": NumericTemplate(
        template_id="ohm_law",
        domain="genie_electrique",
        concept="Loi d'Ohm",
        statement=(
            "Calculer la tension en volts pour une resistance "
            "de {r} ohms traversee par un courant de {i} amperes."
        ),
        expression="{r}*{i}",
        explanation="Appliquer U = R*I = {r}*{i}.",
        parameters=(
            ("r", (5, 10, 15, 20)),
            ("i", (2, 3, 4, 5))
        )
    ),

    "joule_effect": NumericTemplate(
        template_id="joule_effect",
        domain="genie_electrique",
        concept="Effet Joule",
        statement=(
            "Calculer la puissance thermique en watts "
            "pour R={r} ohms et I={i} amperes."
        ),
        expression="{r}*{i}**2",
        explanation="Appliquer P = R*I^2 = {r}*{i}^2.",
        parameters=(
            ("r", (2, 4, 6, 8)),
            ("i", (2, 3, 4, 5))
        )
    ),

    "python_sum": NumericTemplate(
        template_id="python_sum",
        domain="python",
        concept="Somme des elements d'une liste",
        statement=(
            "Quel est le resultat de "
            "sum([{a}, {b}, {c}]) en Python ?"
        ),
        expression="{a}+{b}+{c}",
        explanation="Additionner les valeurs {a}, {b} et {c}.",
        parameters=(
            ("a", (1, 2, 3, 4)),
            ("b", (5, 6, 7, 8)),
            ("c", (9, 10, 11, 12))
        )
    ),

    "revenue": NumericTemplate(
        template_id="revenue",
        domain="management",
        concept="Chiffre d'affaires",
        statement=(
            "Une entreprise vend {q} produits au prix "
            "unitaire de {p} MAD. Calculer son chiffre "
            "d'affaires en MAD."
        ),
        expression="{q}*{p}",
        explanation="Appliquer CA = {q}*{p}.",
        parameters=(
            ("q", (10, 20, 30, 40)),
            ("p", (25, 50, 75, 100))
        )
    )
}


@dataclass(frozen=True)
class NumericVariant:

    variant_id: str
    template_id: str
    domain: str
    concept: str
    parameters: dict
    statement: str
    expression: str
    expected_answer: str
    explanation: str
    bloom_level: str
    difficulty: str
    seed: int
    status: str = "pending_review"
    human_validation_required: bool = True

    def to_dict(self):

        return {
            "variant_type": "numeric",
            **asdict(self)
        }


def compute_answer(expression):

    if not check_math_domain(expression).allowed:
        raise ValueError("Expression mathematique non autorisee.")

    task = MathTask(
        operation="calculate",
        expression=expression
    )

    execution = execute_math_isolated(task)

    if (
        execution.status != "success"
        or execution.result is None
        or execution.result.status != "success"
        or not execution.result.result
    ):
        raise RuntimeError("Echec du calcul scientifique.")

    return execution.result.result


def generate_numeric_variants(
    template_id,
    count=3,
    seed=42
):

    if template_id not in TEMPLATES:
        raise ValueError("Modele parametrique inconnu.")

    if type(count) is not int or not 1 <= count <= 10:
        raise ValueError("Nombre de variantes invalide.")

    if type(seed) is not int:
        raise TypeError("Graine entiere attendue.")

    template = TEMPLATES[template_id]

    names = [
        name for name, _ in template.parameters
    ]

    values = [
        candidates for _, candidates in template.parameters
    ]

    combinations = list(itertools.product(*values))

    rng = random.Random(seed)

    rng.shuffle(combinations)

    variants = []
    used_statements = set()

    for combination in combinations:

        parameters = dict(zip(names, combination))

        # Conserver des equations avec solution entiere.
        if template_id == "linear_equation":

            a = parameters["a"]
            b = parameters["b"]
            c = parameters["c"]

            if (c - b) % a != 0:
                continue

        statement = template.statement.format(**parameters)

        if statement in used_statements:
            continue

        expression = template.expression.format(**parameters)

        answer = compute_answer(expression)

        fingerprint = hashlib.sha256(
            json.dumps(
                {
                    "template": template_id,
                    "parameters": parameters
                },
                sort_keys=True
            ).encode("utf-8")
        ).hexdigest()[:16]

        variants.append(
            NumericVariant(
                variant_id=f"NUM-V-{fingerprint}",
                template_id=template_id,
                domain=template.domain,
                concept=template.concept,
                parameters=parameters,
                statement=statement,
                expression=expression,
                expected_answer=answer,
                explanation=(
                    template.explanation.format(**parameters)
                    + f" Resultat : {answer}."
                ),
                bloom_level=template.bloom_level,
                difficulty=template.difficulty,
                seed=seed
            )
        )

        used_statements.add(statement)

        if len(variants) == count:
            break

    if len(variants) != count:
        raise ValueError(
            "Nombre insuffisant de variantes compatibles."
        )

    return variants
