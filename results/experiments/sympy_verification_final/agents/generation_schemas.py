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


ExerciseType = Literal[
    "theorique",
    "pratique"
]


class ExerciseContent(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    statement: str = Field(
        min_length=15,
        max_length=1500
    )

    expected_answer: str = Field(
        min_length=1,
        max_length=2000
    )

    explanation: str = Field(
        min_length=10,
        max_length=1500
    )

    solution_code: str = Field(
        default="",
        max_length=4000
    )


class GeneratedExercise(BaseModel):

    model_config = ConfigDict(extra="forbid")

    question_id: str
    question_type: ExerciseType

    content: ExerciseContent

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


class SummaryContent(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    title: str = Field(
        min_length=3,
        max_length=120
    )

    definition: str = Field(
        min_length=10,
        max_length=600
    )

    key_points: list[str] = Field(
        min_length=3,
        max_length=6
    )

    example: str = Field(
        min_length=5,
        max_length=1000
    )

    common_mistakes: list[str] = Field(
        min_length=2,
        max_length=4
    )

    takeaway: str = Field(
        min_length=10,
        max_length=400
    )


class GeneratedSummary(BaseModel):

    model_config = ConfigDict(extra="forbid")

    summary_id: str
    content: SummaryContent

    concept: str
    learning_objective: str
    bloom_level: BloomLevel

    source_id: str
    source_file: str
    source_type: Literal["page", "slide"]
    source_number: int
    evidence: str

    status: Literal["pending_review"] = "pending_review"
