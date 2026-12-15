from agents.generation_schemas import GeneratedQCM

from tools.code_extractor import extract_content_code
from tools.static_analyzer import analyze_code
from tools.python_sandbox import execute_python
from tools.answer_comparator import answers_match

from tools.verification_schemas import (
    SandboxLimits,
    SecurityIssue,
    ScientificVerificationReport
)


def verify_qcm(
    item: GeneratedQCM,
    limits: SandboxLimits | None = None
) -> ScientificVerificationReport:

    limits = limits or SandboxLimits()

    content = item.content

    options = {
        "A": content.option_a,
        "B": content.option_b,
        "C": content.option_c,
        "D": content.option_d
    }

    expected = options[content.correct_answer]

    base = {
        "content_id": item.question_id,
        "expected_answer": expected
    }

    # 1. Extraction du code

    extraction = extract_content_code(item)

    if extraction.status != "found":

        return ScientificVerificationReport(
            **base,
            method="none",
            status="not_verifiable",
            explanation=extraction.explanation
        )

    code = extraction.code

    # 2. Analyse statique

    static = analyze_code(code, limits)

    if not static.security_passed:

        return ScientificVerificationReport(
            **base,
            method="static_analysis",
            status="requires_human_review",
            static_analysis=static,
            issues=static.issues,
            explanation=(
                "Le programme ne passe pas "
                "les controles statiques."
            )
        )

    # 3. Execution isolee

    execution = execute_python(code, limits)

    evidence = {
        **base,
        "method": "python",
        "static_analysis": static,
        "execution": execution
    }

    if execution.status != "success":

        return ScientificVerificationReport(
            **evidence,
            status="requires_human_review",
            issues=execution.issues,
            explanation=(
                "Execution non valide : "
                + execution.status
            )
        )

    computed = execution.stdout.strip()

    if not computed:

        return ScientificVerificationReport(
            **evidence,
            status="not_verifiable",
            explanation=(
                "Aucune sortie comparable."
            )
        )

    # 4. Comparaison avec les propositions

    matching = [
        letter
        for letter, option in options.items()
        if answers_match(option, computed)
    ]

    evidence.update({
        "computed_answer": computed,
        "matching_options": matching
    })

    # 5. Plusieurs propositions equivalentes

    if len(matching) > 1:

        return ScientificVerificationReport(
            **evidence,
            status="ambiguous",
            issues=[
                SecurityIssue(
                    category="validation",
                    severity="majeure",
                    message=(
                        "Plusieurs propositions correspondent "
                        "au resultat calcule : "
                        + ", ".join(matching)
                    )
                )
            ],
            explanation=(
                "Le QCM ne possede pas une "
                "reponse unique selon le comparateur."
            )
        )

    # 6. Aucune proposition correspondante

    if not matching:

        return ScientificVerificationReport(
            **evidence,
            status="not_verifiable",
            explanation=(
                "Aucune proposition ne correspond "
                "directement a la sortie du programme. "
                "Verification humaine necessaire."
            )
        )

    # 7. Mauvaise reponse indiquee

    if matching[0] != content.correct_answer:

        return ScientificVerificationReport(
            **evidence,
            status="incorrect",
            issues=[
                SecurityIssue(
                    category="validation",
                    severity="majeure",
                    message=(
                        "Reponse indiquee : "
                        + content.correct_answer
                        + " ; proposition calculee : "
                        + matching[0]
                    )
                )
            ],
            explanation=(
                "La reponse indiquee ne correspond "
                "pas au resultat execute."
            )
        )

    # 8. Correspondance unique

    return ScientificVerificationReport(
        **evidence,
        status="verified",
        explanation=(
            "La proposition indiquee correspond "
            "uniquement a la sortie du programme "
            "selon le comparateur. "
            "Validation pedagogique encore necessaire."
        )
    )
