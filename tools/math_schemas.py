from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)


MathOperation = Literal[
    "calculate",
    "simplify",
    "solve",
    "differentiate",
    "integrate",
    "definite_integral"
]


class MathTask(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        frozen=True
    )

    operation: MathOperation

    expression: str = Field(
        min_length=1,
        max_length=300
    )

    variable: Literal[
        "x", "y", "z", "t"
    ] = "x"

    lower: str | None = Field(
        default=None,
        max_length=300
    )

    upper: str | None = Field(
        default=None,
        max_length=300
    )

    @model_validator(mode="after")
    def validate_task(self):

        if not self.expression.strip():
            raise ValueError(
                "Expression vide."
            )

        if self.operation == "solve":

            if self.expression.count("=") != 1:
                raise ValueError(
                    "Une equation doit contenir "
                    "une egalite unique."
                )

        elif "=" in self.expression:

            raise ValueError(
                "Egalite reservee aux equations."
            )

        if self.operation == "definite_integral":

            if self.lower is None or self.upper is None:
                raise ValueError(
                    "Deux bornes sont necessaires."
                )

            if not self.lower.strip() or not self.upper.strip():
                raise ValueError(
                    "Les bornes ne peuvent pas etre vides."
                )

        elif self.lower is not None or self.upper is not None:

            raise ValueError(
                "Bornes reservees aux integrales definies."
            )

        return self
