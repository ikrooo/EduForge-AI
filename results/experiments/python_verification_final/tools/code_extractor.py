import re

from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary
)


class CodeExtractionResult(BaseModel):

    model_config = ConfigDict(extra="forbid")

    status: Literal[
        "found",
        "missing",
        "multiple_blocks",
        "unsupported"
    ]

    code: str | None = None

    source_field: str | None = None

    blocks: list[str] = Field(default_factory=list)

    explanation: str


PYTHON_BLOCK = re.compile(
    r"^[ \t]*```(?:python|py)[ \t]*\r?\n"
    r"(.*?)"
    r"^[ \t]*```[ \t]*(?=\r?$)",
    re.DOTALL | re.IGNORECASE | re.MULTILINE
)


def extract_code(
    text: str,
    source_field: str,
    allow_raw: bool = False
) -> CodeExtractionResult:

    text = text.strip()

    if not text:

        return CodeExtractionResult(
            status="missing",
            source_field=source_field,
            explanation="Aucun code disponible."
        )

    matches = PYTHON_BLOCK.findall(text)

    blocks = [
        block.strip("\n\r")
        for block in matches
        if block.strip()
    ]

    if len(matches) > 1:

        return CodeExtractionResult(
            status="multiple_blocks",
            source_field=source_field,
            blocks=blocks,
            explanation=(
                "Plusieurs blocs Python detectes. "
                "Selection manuelle necessaire."
            )
        )

    if len(blocks) == 1:

        return CodeExtractionResult(
            status="found",
            code=blocks[0],
            source_field=source_field,
            blocks=blocks,
            explanation="Bloc Python Markdown extrait."
        )

    if "```" in text:

        return CodeExtractionResult(
            status="unsupported",
            source_field=source_field,
            explanation=(
                "Bloc Markdown non reconnu "
                "ou incomplet."
            )
        )

    if allow_raw:

        return CodeExtractionResult(
            status="found",
            code=text,
            source_field=source_field,
            blocks=[text],
            explanation="Code brut extrait."
        )

    return CodeExtractionResult(
        status="missing",
        source_field=source_field,
        explanation=(
            "Aucun bloc Python explicite detecte."
        )
    )


def extract_content_code(item) -> CodeExtractionResult:

    if isinstance(item, GeneratedExercise):

        return extract_code(
            item.content.solution_code,
            source_field="solution_code",
            allow_raw=True
        )

    if isinstance(item, GeneratedQCM):

        return extract_code(
            item.content.question,
            source_field="question",
            allow_raw=False
        )

    if isinstance(item, GeneratedSummary):

        return extract_code(
            item.content.example,
            source_field="example",
            allow_raw=False
        )

    return CodeExtractionResult(
        status="unsupported",
        explanation="Type de contenu non pris en charge."
    )
