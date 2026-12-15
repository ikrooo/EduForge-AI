from pathlib import Path

import dspy

from optimization.lm_config import create_lm
from optimization.programs import build_program


PROJECT_ROOT = Path(__file__).resolve().parent.parent

OPTIMIZED_PROGRAM_PATH = (
    PROJECT_ROOT
    / "results"
    / "dspy"
    / "optimized_direct.json"
)

SUPPORTED_DOMAINS = {
    "mathematiques",
    "python",
    "cybersecurite",
    "genie_electrique",
    "management"
}


class PedagogicalQAService:

    def __init__(self, optimized=True, lm=None):

        self.optimized = optimized
        self.lm = lm if lm is not None else create_lm()
        self.program = build_program("direct")

        if optimized:

            if not OPTIMIZED_PROGRAM_PATH.is_file():
                raise FileNotFoundError(
                    "Programme DSPy optimise indisponible."
                )

            self.program.load(
                str(OPTIMIZED_PROGRAM_PATH)
            )

    def answer(self, domain, passage, question):

        if domain not in SUPPORTED_DOMAINS:
            raise ValueError("Domaine non pris en charge.")

        for name, value, limit in (
            ("passage", passage, 12000),
            ("question", question, 2000)
        ):

            if not isinstance(value, str):
                raise TypeError(f"{name} doit etre textuel.")

            if not value.strip():
                raise ValueError(f"{name} est vide.")

            if len(value) > limit:
                raise ValueError(f"{name} trop long.")

        with dspy.context(lm=self.lm):

            prediction = self.program(
                domain=domain,
                passage=passage,
                question=question
            )

        answer = getattr(prediction, "answer", None)

        if not isinstance(answer, str):
            raise ValueError("Reponse DSPy invalide.")

        answer = answer.strip()

        if not answer:
            raise ValueError("Reponse DSPy vide.")

        if len(answer) > 2000:
            raise ValueError("Reponse DSPy trop longue.")

        if answer.casefold() in {
            "{answer}",
            "{{answer}}",
            "[answer]",
            "<answer>"
        }:
            raise ValueError(
                "Placeholder non remplace dans la reponse."
            )

        return {
            "domain": domain,
            "answer": answer,
            "optimized": self.optimized,
            "status": "generated",
            "human_validation_required": True
        }
