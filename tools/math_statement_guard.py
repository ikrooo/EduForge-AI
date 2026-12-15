import re

from tools.math_domain_guard import DomainCheck
from tools.math_task_extractor import MATH_BLOCK_PATTERN


CANONICAL_INTRODUCTION = (
    "Traiter l'instruction mathematique suivante."
)


def check_math_statement(statement: str) -> DomainCheck:

    if not isinstance(statement, str):

        return DomainCheck(
            allowed=False,
            explanation="Enonce non textuel."
        )

    if len(statement) > 20000:

        return DomainCheck(
            allowed=False,
            explanation="Enonce trop volumineux."
        )

    blocks = list(
        MATH_BLOCK_PATTERN.finditer(statement)
    )

    if len(blocks) != 1:

        return DomainCheck(
            allowed=False,
            explanation="Instruction mathematique unique requise."
        )

    block = blocks[0]

    before = statement[:block.start()].strip()
    after = statement[block.end():].strip()

    if before != CANONICAL_INTRODUCTION or after:

        return DomainCheck(
            allowed=False,
            explanation=(
                "Le texte entourant le bloc mathematique "
                "necessite une validation humaine."
            )
        )

    return DomainCheck(
        allowed=True,
        explanation=(
            "Enonce structure sans instruction "
            "mathematique concurrente."
        )
    )
