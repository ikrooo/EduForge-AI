from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    model_validator
)

from agents.schemas import BloomLevel


Difficulty = Literal[
    "Facile",
    "Intermédiaire",
    "Difficile"
]

AnswerLetter = Literal["A", "B", "C", "D"]


class QCMContent(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    question: str = Field(
        min_length=10,
        max_length=500
    )

    option_a: str = Field(min_length=1, max_length=300)
    option_b: str = Field(min_length=1, max_length=300)
    option_c: str = Field(min_length=1, max_length=300)
    option_d: str = Field(min_length=1, max_length=300)

    correct_answer: AnswerLetter

    explanation: str = Field(
        min_length=10,
        max_length=600
    )

    @model_validator(mode="after")
    def validate_options(self):

        options = [
            self.option_a,
            self.option_b,
            self.option_c,
            self.option_d
        ]

        normalized = {
            " ".join(option.casefold().split())
            for option in options
        }

        if len(normalized) != 4:
            raise ValueError(
                "Les quatre propositions doivent etre distinctes."
            )

        return self


class GeneratedQCM(BaseModel):

    model_config = ConfigDict(extra="forbid")

    question_id: str
    question_type: Literal["qcm"] = "qcm"

    content: QCMContent

    concept: str
    learning_objective: str
    bloom_level: BloomLevel
    difficulty: Difficulty

    source_id: str
    source_file: str
    source_type: Literal["page", "slide"]
    source_number: int
    evidence: str

    status: Literal["pending_review"] = "pending_review"
