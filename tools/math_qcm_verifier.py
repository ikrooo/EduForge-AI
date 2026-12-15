from agents.generation_schemas import GeneratedQCM

from tools.math_schemas import MathTask

from tools.math_executor import execute_math_task

from tools.math_answer_comparator import (
    compare_math_answer
)

from tools.verification_schemas import (
    ScientificVerificationReport,
    SecurityIssue
)


def verify_math_qcm(
    item: GeneratedQCM,
    task: MathTask
) -> ScientificVerificationReport:

    content = item.content

    options = {
        "A": content.option_a,
        "B": content.option_b,
        "C": content.option_c,
        "D": content.option_d
    }

    base = {
        "content_id": item.question_id,
        "method": "sympy",
        "expected_answer": options[content.correct_answer]
    }

    # Calcul independant

    result = execute_math_task(task)

    if result.status != "success":

        return ScientificVerificationReport(
            **base,
            status="not_verifiable",
            explanation=result.explanation
        )

    computed = result.result

    base["computed_answer"] = computed

    # Comparaison des quatre propositions

    comparisons = {
        letter: compare_math_answer(
            task,
            computed,
            answer
        )
        for letter, answer in options.items()
    }

    matching = [
        letter
        for letter, comparison in comparisons.items()
        if comparison.equivalent is True
    ]

    uncertain = [
        letter
        for letter, comparison in comparisons.items()
        if comparison.status not in (
            "equivalent",
            "different"
        )
    ]

    base["matching_options"] = matching

    # Plusieurs bonnes reponses

    if len(matching) > 1:

        return ScientificVerificationReport(
            **base,
            status="ambiguous",
            explanation=(
                "Plusieurs propositions sont "
                "mathematiquement equivalentes."
            ),
            issues=[
                SecurityIssue(
                    category="validation",
                    severity="majeure",
                    message=(
                        "Reponses equivalentes : "
                        + ", ".join(matching)
                    )
                )
            ]
        )

    # Comparaisons incertaines

    if uncertain:

        return ScientificVerificationReport(
            **base,
            status="requires_human_review",
            explanation=(
                "Propositions non verifiables : "
                + ", ".join(uncertain)
            )
        )

    # Mauvaise reponse ou aucune bonne proposition

    if matching != [content.correct_answer]:

        return ScientificVerificationReport(
            **base,
            status="incorrect",
            explanation=(
                "La reponse indiquee ne correspond "
                "pas au resultat mathematique."
            ),
            issues=[
                SecurityIssue(
                    category="validation",
                    severity="majeure",
                    message=(
                        "Resultat calcule : "
                        + computed
                    )
                )
            ]
        )

    return ScientificVerificationReport(
        **base,
        status="verified",
        explanation=(
            "Une seule proposition correspond "
            "au resultat mathematique calcule. "
            "Validation pedagogique obligatoire."
        )
    )
