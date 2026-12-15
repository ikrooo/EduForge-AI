from agents.critic_schemas import (
    HybridReview,
    DetectedIssue
)

from tools.verification_schemas import (
    ScientificVerificationReport
)


BLOCKING_STATUSES = {
    "incorrect",
    "ambiguous",
    "not_verifiable",
    "requires_human_review"
}


def scientific_feedback(
    report: ScientificVerificationReport
) -> list[DetectedIssue]:

    if report.status not in BLOCKING_STATUSES:
        return []

    evidence = [
        f"Statut scientifique : {report.status}",
        report.explanation
    ]

    if report.expected_answer is not None:
        evidence.append(
            f"Reponse attendue : {report.expected_answer}"
        )

    if report.computed_answer is not None:
        evidence.append(
            f"Resultat calcule : {report.computed_answer}"
        )

    if report.matching_options:
        evidence.append(
            "Options correspondantes : "
            + ", ".join(report.matching_options)
        )

    if report.execution is not None:

        evidence.append(
            "Execution : " + report.execution.status
        )

        if report.execution.stderr:
            evidence.append(
                report.execution.stderr[:180]
            )

    for issue in report.issues:
        evidence.append(issue.message)

    suggestions = {
        "incorrect": (
            "Verifier le programme et recalculer "
            "la reponse attendue."
        ),
        "ambiguous": (
            "Creer des propositions distinctes "
            "avec une seule bonne reponse."
        ),
        "not_verifiable": (
            "Rendre le contenu verifiable lorsque "
            "sa nature le permet, sans inventer de donnees."
        ),
        "requires_human_review": (
            "Corriger les anomalies identifiees "
            "et respecter les restrictions de la sandbox."
        )
    }

    criterion = (
        "completeness"
        if report.status == "not_verifiable"
        else "accuracy"
    )

    return [
        DetectedIssue(
            criterion=criterion,
            severity="majeure",
            description=" | ".join(evidence)[:500],
            suggestion=suggestions[report.status]
        )
    ]


def enrich_review(
    review: HybridReview,
    report: ScientificVerificationReport
) -> HybridReview:

    if review.content_id != report.content_id:
        raise ValueError(
            "Les rapports concernent des contenus differents."
        )

    feedback = scientific_feedback(report)

    if not feedback:
        return review.model_copy(deep=True)

    data = review.model_dump()

    data["final_issues"] += [
        item.model_dump()
        for item in feedback
    ]

    data["decision"] = "needs_revision"

    return HybridReview.model_validate(data)
