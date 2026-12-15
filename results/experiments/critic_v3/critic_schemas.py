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


class SolverResult(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    status: Literal[
        "solvable",
        "ambiguous",
        "insufficient_information"
    ]

    answer: Literal["A", "B", "C", "D", "NONE"]

    reasoning: str = Field(
        min_length=5,
        max_length=800
    )

    @model_validator(mode="after")
    def validate_answer(self):

        if self.status == "solvable":
            if self.answer == "NONE":
                raise ValueError(
                    "Une question resoluble exige une reponse."
                )

        elif self.answer != "NONE":
            raise ValueError(
                "Une question non resoluble exige NONE."
            )

        return self


class HybridReview(BaseModel):

    model_config = ConfigDict(extra="forbid")

    content_id: str

    critic_report: CriticReport

    solver_result: SolverResult | None = None

    solver_comparison: Literal[
        "answer_agreement",
        "answer_mismatch",
        "ambiguous_question",
        "missing_information",
        "not_applicable"
    ]

    deterministic_issues: list[DetectedIssue]

    final_issues: list[DetectedIssue]

    decision: Literal[
        "accepted_by_critic",
        "needs_revision"
    ]

    final_verification_required: Literal[True] = True
