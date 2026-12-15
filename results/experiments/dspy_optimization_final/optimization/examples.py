import dspy

from optimization.dataset import load_split


INPUT_FIELDS = (
    "domain",
    "passage",
    "question"
)


def to_dspy_example(row):

    required = {
        "id",
        "domain",
        "passage",
        "question",
        "answer"
    }

    if not isinstance(row, dict):
        raise ValueError("Exemple invalide.")

    if set(row) != required:
        raise ValueError("Champs incompatibles.")

    if not all(
        isinstance(value, str) and value.strip()
        for value in row.values()
    ):
        raise ValueError("Champ invalide ou vide.")

    return dspy.Example(
        domain=row["domain"],
        passage=row["passage"],
        question=row["question"],
        answer=row["answer"]
    ).with_inputs(*INPUT_FIELDS)


def load_dspy_examples(split):

    return [
        to_dspy_example(row)
        for row in load_split(split)
    ]
