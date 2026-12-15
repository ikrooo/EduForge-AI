from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    model_validator
)


Criterion = Literal[
    "accuracy",
    "alignment",
    "completeness",
    "explanation",
    "bloom",
    "difficulty"
]

Severity = Literal[
    "mineure",
    "majeure",
    "critique"
]


class EvaluationScores(BaseModel):

    model_config = ConfigDict(extra="forbid")

    accuracy: int = Field(ge=0, le=10)
    alignment: int = Field(ge=0, le=10)
    completeness: int = Field(ge=0, le=10)
    explanation: int = Field(ge=0, le=10)
    bloom: int = Field(ge=0, le=10)
    difficulty: int = Field(ge=0, le=10)

    def weighted_score(self):

        score = (
            self.accuracy * 0.30
            + self.alignment * 0.20
            + self.completeness * 0.15
            + self.explanation * 0.15
            + self.bloom * 0.10
            + self.difficulty * 0.10
        )

        return round(score * 10, 2)


class DetectedIssue(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    criterion: Criterion
    severity: Severity

    description: str = Field(
        min_length=5,
        max_length=500
    )

    suggestion: str = Field(
        min_length=5,
        max_length=500
    )


class CriticContent(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    scores: EvaluationScores

    issues: list[DetectedIssue] = Field(
        max_length=8
    )

    feedback: str = Field(
        min_length=5,
        max_length=700
    )

    @model_validator(mode="after")
    def validate_consistency(self):

        if min(self.scores.model_dump().values()) < 8:
            if not self.issues:
                raise ValueError(
                    "Un score inferieur a 8 exige une justification."
                )

        return self


class CriticReport(BaseModel):

    model_config = ConfigDict(extra="forbid")

    review_id: str
    content_id: str

    evaluation: CriticContent

    global_score: float = Field(
        ge=0,
        le=100
    )

    decision: Literal[
        "accepted_by_critic",
        "needs_revision"
    ]

    source_id: str
    iteration: int = Field(ge=1)
