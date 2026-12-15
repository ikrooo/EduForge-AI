from agents.generation_schemas import GeneratedExercise

from tools.math_schemas import MathTask

from tools.math_executor import execute_math_task

from tools.math_answer_comparator import (
    compare_math_answer
)

from tools.verification_schemas import (
    ScientificVerificationReport,
    SecurityIssue
)


def verify_math_exercise(
    item: GeneratedExercise,
    task: MathTask
) -> ScientificVerificationReport:

    expected = item.content.expected_answer

    base = {
        "content_id": item.question_id,
        "method": "sympy",
        "expected_answer": expected
    }

    # Calcul mathematique independant

    result = execute_math_task(task)

    if result.status != "success":

        return ScientificVerificationReport(
            **base,
            status="not_verifiable",
            explanation=result.explanation
        )

    computed = result.result

    base["computed_answer"] = computed

    # Comparaison mathematique

    comparison = compare_math_answer(
        task,
        computed,
        expected
    )

    # Reponse mathematiquement equivalente

    if comparison.equivalent is True:

        return ScientificVerificationReport(
            **base,
            status="verified",
            explanation=(
                comparison.explanation
                + " Validation pedagogique obligatoire."
            )
        )

    # Reponse incorrecte

    if comparison.equivalent is False:

        return ScientificVerificationReport(
            **base,
            status="incorrect",
            explanation=(
                "La reponse attendue differe "
                "du resultat mathematique calcule."
            ),
            issues=[
                SecurityIssue(
                    category="validation",
                    severity="majeure",
                    message=(
                        f"Reponse attendue : {expected} ; "
                        f"Resultat calcule : {computed}"
                    )
                )
            ]
        )

    # Comparaison incertaine

    return ScientificVerificationReport(
        **base,
        status="requires_human_review",
        explanation=(
            "Comparaison mathematique incertaine. "
            + comparison.explanation
        )
    )
