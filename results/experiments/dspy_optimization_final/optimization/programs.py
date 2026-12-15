import dspy

from optimization.signatures import PedagogicalQA


class DirectQA(dspy.Module):

    def __init__(self):
        super().__init__()

        self.predictor = dspy.Predict(PedagogicalQA)

    def forward(self, domain, passage, question):

        return self.predictor(
            domain=domain,
            passage=passage,
            question=question
        )


class ReasoningQA(dspy.Module):

    def __init__(self):
        super().__init__()

        self.predictor = dspy.ChainOfThought(
            PedagogicalQA
        )

    def forward(self, domain, passage, question):

        return self.predictor(
            domain=domain,
            passage=passage,
            question=question
        )


def build_program(strategy="direct"):

    if strategy == "direct":
        return DirectQA()

    if strategy == "reasoning":
        return ReasoningQA()

    raise ValueError(
        f"Strategie DSPy inconnue : {strategy}"
    )
