import re

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary
)

from tools.qcm_verifier import verify_qcm
from tools.math_verification_isolation import verify_math_isolated
from tools.practical_verifier import verify_practical_exercise

from tools.verification_schemas import (
    SandboxLimits,
    ScientificVerificationReport
)


PROGRAMMING_PATTERN = re.compile(
    r"```|\b(?:programme|script|code|"
    r"algorithme|exécution|execution|"
    r"affiche|sortie|print)\b",
    re.IGNORECASE
)


def verify_content(
    item,
    limits: SandboxLimits | None = None
) -> ScientificVerificationReport:

    limits = limits or SandboxLimits()

    # Verification mathematique prioritaire

    statement = None

    if isinstance(item, GeneratedQCM):
        statement = item.content.question

    elif isinstance(item, GeneratedExercise):
        statement = item.content.statement

    if statement is not None and re.search(
        '^[ \\t]*```math\\b',
        statement,
        re.MULTILINE | re.IGNORECASE
    ):

        return verify_math_isolated(item)

    # Verification Python et evaluation pedagogique

    # QCM

    if isinstance(item, GeneratedQCM):

        report = verify_qcm(item, limits)

        programming_question = bool(
            PROGRAMMING_PATTERN.search(
                item.content.question
            )
        )

        if (
            report.status == "not_verifiable"
            and report.method == "none"
            and not programming_question
        ):

            return ScientificVerificationReport(
                content_id=item.question_id,
                method="none",
                status="not_applicable",
                explanation=(
                    "Aucun programme explicite a executer. "
                    "Evaluation pedagogique necessaire."
                )
            )

        return report

    # Exercices

    if isinstance(item, GeneratedExercise):

        if item.question_type == "pratique":

            return verify_practical_exercise(
                item, limits
            )

        return ScientificVerificationReport(
            content_id=item.question_id,
            method="none",
            status="not_applicable",
            explanation=(
                "Exercice theorique necessitant "
                "une evaluation pedagogique."
            )
        )

    # Fiches de revision

    if isinstance(item, GeneratedSummary):

        return ScientificVerificationReport(
            content_id=item.summary_id,
            method="none",
            status="not_applicable",
            explanation=(
                "Fiche de revision necessitant "
                "une evaluation pedagogique."
            )
        )

    raise TypeError(
        "Type de contenu non pris en charge."
    )
