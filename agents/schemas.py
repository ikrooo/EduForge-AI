import re
from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator
)


BloomLevel = Literal[
    "Mémoriser",
    "Comprendre",
    "Appliquer",
    "Analyser",
    "Évaluer",
    "Créer"
]

BLOOM_LEVELS = {
    "mémoriser", "comprendre", "appliquer",
    "analyser", "évaluer", "créer"
}


class LearningObjective(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    objective: str = Field(min_length=5, max_length=220)
    concept: str = Field(min_length=2, max_length=80)
    bloom_level: BloomLevel
    source_id: str = Field(min_length=1)
    evidence: str = Field(min_length=5, max_length=350)

    @field_validator("concept")
    @classmethod
    def validate_concept(cls, value):

        if value.casefold() in BLOOM_LEVELS:
            raise ValueError(
                "Une notion ne peut pas etre un niveau de Bloom."
            )

        if any(c in value for c in "{}[]"):
            raise ValueError(
                "La notion doit etre un nom simple."
            )

        if re.search(
            r"_(page|slide)_\d+",
            value,
            re.IGNORECASE
        ):
            raise ValueError(
                "La notion ne peut pas etre un identifiant."
            )

        return value


class BatchAnalysis(BaseModel):

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=100)
    objectives: list[LearningObjective] = Field(
        min_length=1,
        max_length=4
    )
    summary: str = Field(min_length=1, max_length=300)


class CourseAnalysis(BaseModel):

    title: str
    concepts: list[str] = Field(min_length=1)
    objectives: list[LearningObjective] = Field(min_length=1)
    summary: str


class PassageAnalysis(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    concept: str = Field(
        min_length=2,
        max_length=60
    )

    objective: str = Field(
        min_length=5,
        max_length=180
    )

    bloom_level: BloomLevel

    evidence: str = Field(
        min_length=5,
        max_length=350
    )


class EvidenceSelection(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    concept: str = Field(
        min_length=2,
        max_length=60
    )

    objective: str = Field(
        min_length=5,
        max_length=180
    )

    bloom_level: BloomLevel

    evidence_id: str = Field(
        pattern=r"^E[1-9][0-9]*$"
    )
