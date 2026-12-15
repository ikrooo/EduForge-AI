import re

from agents.generation_schemas import QCMContent


def normalize_qcm(content: QCMContent) -> QCMContent:
    """
    Supprime un bloc final de propositions dupliquees
    uniquement si elles correspondent aux quatre
    propositions stockees separement.
    """

    question = content.question.strip()

    pattern = (
        r"\n\s*A[.)]\s+([^\n]+)"
        r"\n\s*B[.)]\s+([^\n]+)"
        r"\n\s*C[.)]\s+([^\n]+)"
        r"\n\s*D[.)]\s+([^\n]+)\s*$"
    )

    match = re.search(pattern, question)

    if not match:
        return content

    def normalize_text(value):
        return " ".join(value.casefold().split())

    expected = [
        content.option_a,
        content.option_b,
        content.option_c,
        content.option_d
    ]

    actual = list(match.groups())

    if [
        normalize_text(value) for value in actual
    ] != [
        normalize_text(value) for value in expected
    ]:
        return content

    data = content.model_dump()

    data["question"] = question[:match.start()].strip()

    return QCMContent.model_validate(data)
