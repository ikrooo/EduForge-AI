from agents.generation_schemas import GeneratedExercise

from tools.code_extractor import extract_content_code
from tools.static_analyzer import analyze_code
from tools.python_sandbox import execute_python
from tools.answer_comparator import answers_match

from tools.verification_schemas import (
    SandboxLimits,
    SecurityIssue,
    ScientificVerificationReport
)


def verify_practical_exercise(
    item: GeneratedExercise,
    limits: SandboxLimits | None = None
) -> ScientificVerificationReport:

    limits = limits or SandboxLimits()

    content_id = item.question_id
    expected = item.content.expected_answer

    # 1. Type de contenu

    if item.question_type != "pratique":

        return ScientificVerificationReport(
            content_id=content_id,
            method="none",
            status="not_applicable",
            expected_answer=expected,
            explanation=(
                "Ce contenu ne constitue pas "
                "un exercice pratique."
            )
        )

    # 2. Extraction du programme

    extraction = extract_content_code(item)

    if extraction.status != "found":

        return ScientificVerificationReport(
            content_id=content_id,
            method="none",
            status="not_verifiable",
            expected_answer=expected,
            explanation=extraction.explanation
        )

    code = extraction.code

    # 3. Analyse statique

    static = analyze_code(code, limits)

    if not static.security_passed:

        return ScientificVerificationReport(
            content_id=content_id,
            method="static_analysis",
            status="requires_human_review",
            expected_answer=expected,
            static_analysis=static,
            issues=static.issues,
            explanation=(
                "Le programme ne passe pas "
                "les controles statiques."
            )
        )

    # 4. Execution isolee

    execution = execute_python(code, limits)

    if execution.status != "success":

        return ScientificVerificationReport(
            content_id=content_id,
            method="python",
            status="requires_human_review",
            expected_answer=expected,
            static_analysis=static,
            execution=execution,
            issues=execution.issues,
            explanation=(
                "Execution non valide : "
                + execution.status
            )
        )

    # 5. Recuperation du resultat

    computed = execution.stdout.strip()

    if not computed:

        return ScientificVerificationReport(
            content_id=content_id,
            method="python",
            status="not_verifiable",
            expected_answer=expected,
            static_analysis=static,
            execution=execution,
            explanation=(
                "Le programme ne produit "
                "aucune sortie comparable."
            )
        )

    # 6. Comparaison des resultats

    match = answers_match(
        expected,
        computed
    )

    if match:

        return ScientificVerificationReport(
            content_id=content_id,
            method="python",
            status="verified",
            expected_answer=expected,
            computed_answer=computed,
            static_analysis=static,
            execution=execution,
            explanation=(
                "La sortie du programme correspond "
                "a la reponse attendue. "
                "Une validation pedagogique reste necessaire."
            )
        )

    return ScientificVerificationReport(
        content_id=content_id,
        method="python",
        status="incorrect",
        expected_answer=expected,
        computed_answer=computed,
        static_analysis=static,
        execution=execution,
        issues=[
            SecurityIssue(
                category="validation",
                severity="majeure",
                message=(
                    "La sortie calculee differe "
                    "de la reponse attendue."
                )
            )
        ],
        explanation=(
            "Incoherence entre le resultat execute "
            "et la reponse attendue."
        )
    )
