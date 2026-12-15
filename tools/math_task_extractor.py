import re

from dataclasses import dataclass

from pydantic import ValidationError

from tools.math_schemas import MathTask
from tools.math_domain_guard import check_math_domain


MATH_BLOCK_PATTERN = re.compile(
    r"^[ \t]*```math[ \t]*\r?\n"
    r"(.*?)"
    r"^[ \t]*```[ \t]*$",
    re.MULTILINE | re.DOTALL | re.IGNORECASE
)


@dataclass(frozen=True)
class MathExtractionResult:

    status: str
    task: MathTask | None = None
    explanation: str = ""


def extract_math_task(
    statement: str
) -> MathExtractionResult:

    if not isinstance(statement, str):

        return MathExtractionResult(
            status="invalid",
            explanation="Enonce non textuel."
        )

    if len(statement) > 20000:

        return MathExtractionResult(
            status="invalid",
            explanation="Enonce trop volumineux."
        )

    blocks = MATH_BLOCK_PATTERN.findall(
        statement
    )

    markers = re.findall(
        r"^[ \t]*```math\b",
        statement,
        re.MULTILINE | re.IGNORECASE
    )

    if not markers:

        return MathExtractionResult(
            status="missing",
            explanation="Aucun bloc mathematique."
        )

    if len(markers) > 1:

        return MathExtractionResult(
            status="multiple_blocks",
            explanation="Plusieurs instructions mathematiques."
        )

    if len(blocks) != 1:

        return MathExtractionResult(
            status="invalid",
            explanation="Bloc mathematique incomplet."
        )

    raw = blocks[0].strip()

    if len(raw.encode("utf-8")) > 8192:

        return MathExtractionResult(
            status="invalid",
            explanation="Instruction trop volumineuse."
        )

    try:

        task = MathTask.model_validate_json(raw)

    except ValidationError:

        return MathExtractionResult(
            status="invalid",
            explanation="Instruction JSON invalide."
        )

    expressions = [task.expression]

    if task.lower is not None:
        expressions.append(task.lower)

    if task.upper is not None:
        expressions.append(task.upper)

    for expression in expressions:

        domain = check_math_domain(expression)

        if not domain.allowed:

            return MathExtractionResult(
                status="restricted",
                explanation=domain.explanation
            )

    return MathExtractionResult(
        status="found",
        task=task,
        explanation=(
            "Instruction mathematique extraite "
            "et controlee."
        )
    )
