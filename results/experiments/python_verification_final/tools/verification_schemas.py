from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    model_validator
)


ExecutionStatus = Literal[
    "success",
    "syntax_error",
    "security_rejected",
    "runtime_error",
    "timeout",
    "resource_limit",
    "isolation_unavailable",
    "internal_error"
]


VerificationStatus = Literal[
    "verified",
    "incorrect",
    "ambiguous",
    "not_applicable",
    "not_verifiable",
    "requires_human_review"
]


class StrictModel(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )


# ==========================================
# PROBLEME DETECTE
# ==========================================

class SecurityIssue(StrictModel):

    category: Literal[
        "syntax",
        "security",
        "execution",
        "resource",
        "validation"
    ]

    severity: Literal[
        "mineure",
        "majeure",
        "critique"
    ]

    message: str = Field(min_length=1)

    line: int | None = Field(
        default=None,
        ge=1
    )


# ==========================================
# LIMITES D'EXECUTION
# ==========================================

class SandboxLimits(StrictModel):

    timeout_seconds: float = Field(
        default=3.0,
        gt=0,
        le=10
    )

    cpu_seconds: int = Field(
        default=2,
        ge=1,
        le=5
    )

    memory_mb: int = Field(
        default=128,
        ge=64,
        le=256
    )

    max_output_bytes: int = Field(
        default=4096,
        ge=128,
        le=16384
    )

    max_code_chars: int = Field(
        default=10000,
        ge=100,
        le=20000
    )


# ==========================================
# RESULTAT DE L'ANALYSE STATIQUE
# ==========================================

class StaticAnalysisResult(StrictModel):

    syntax_valid: bool

    security_passed: bool

    issues: list[SecurityIssue] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_consistency(self):

        if not self.syntax_valid and self.security_passed:
            raise ValueError(
                "Une syntaxe invalide ne peut pas "
                "passer le controle statique."
            )

        if self.security_passed and any(
            issue.severity in ("majeure", "critique")
            for issue in self.issues
        ):
            raise ValueError(
                "Un probleme grave interdit "
                "l'acceptation statique."
            )

        return self


# ==========================================
# RESULTAT DE L'EXECUTION
# ==========================================

class ExecutionResult(StrictModel):

    status: ExecutionStatus

    stdout: str = ""

    stderr: str = ""

    exit_code: int | None = None

    duration_seconds: float = Field(
        default=0,
        ge=0
    )

    execution_performed: bool = False

    isolation_backend: Literal[
        "bubblewrap",
        "none"
    ] = "none"

    isolation_active: bool = False

    issues: list[SecurityIssue] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_execution(self):

        if self.isolation_active:
            if self.isolation_backend == "none":
                raise ValueError(
                    "Backend d'isolation absent."
                )

        if self.status == "success":

            if not self.execution_performed:
                raise ValueError(
                    "Execution non effectuee."
                )

            if not self.isolation_active:
                raise ValueError(
                    "Execution sans isolation."
                )

            if self.exit_code != 0:
                raise ValueError(
                    "Code de sortie invalide."
                )

        return self


# ==========================================
# RAPPORT DE VERIFICATION SCIENTIFIQUE
# ==========================================

class ScientificVerificationReport(StrictModel):

    content_id: str = Field(min_length=1)

    method: Literal[
        "python",
        "sympy",
        "static_analysis",
        "none"
    ]

    status: VerificationStatus

    expected_answer: str | None = None

    computed_answer: str | None = None

    matching_options: list[
        Literal["A", "B", "C", "D"]
    ] = Field(default_factory=list)

    static_analysis: StaticAnalysisResult | None = None

    execution: ExecutionResult | None = None

    explanation: str = Field(min_length=1)

    issues: list[SecurityIssue] = Field(
        default_factory=list
    )

    human_validation_required: Literal[True] = True

    @model_validator(mode="after")
    def validate_verification(self):

        if self.status == "verified":

            if self.method not in ("python", "sympy"):
                raise ValueError(
                    "Une preuve scientifique est requise."
                )

            if self.expected_answer is None:
                raise ValueError(
                    "Reponse attendue absente."
                )

            if self.computed_answer is None:
                raise ValueError(
                    "Resultat calcule absent."
                )

            if len(self.matching_options) > 1:
                raise ValueError(
                    "Plusieurs propositions correspondent."
                )

            if self.method == "python":

                if self.static_analysis is None:
                    raise ValueError(
                        "Analyse statique absente."
                    )

                if not self.static_analysis.security_passed:
                    raise ValueError(
                        "Controle statique non valide."
                    )

                if (
                    self.execution is None
                    or self.execution.status != "success"
                ):
                    raise ValueError(
                        "Execution Python non valide."
                    )

            if any(
                issue.severity in ("majeure", "critique")
                for issue in self.issues
            ):
                raise ValueError(
                    "Problemes graves non resolus."
                )

        return self
