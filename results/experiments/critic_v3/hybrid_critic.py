from agents.critic import evaluate_content

from agents.critic_schemas import (
    HybridReview,
    DetectedIssue
)

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedSummary
)

from agents.solver import (
    solve_qcm,
    compare_answers
)

from tools.content_checks import check_content


def merge_issues(*groups):

    result = []
    seen = set()

    for group in groups:

        for issue in group:

            key = (
                issue.criterion,
                issue.severity,
                issue.description.strip().casefold()
            )

            if key not in seen:
                seen.add(key)
                result.append(issue)

    return result


def evaluate_hybrid(
    item,
    chunk,
    iteration=1,
    critic_llm=None,
    solver_llm=None
):

    content_id = (
        item.summary_id
        if isinstance(item, GeneratedSummary)
        else item.question_id
    )

    deterministic_issues = check_content(item)

    solver_result = None
    comparison = "not_applicable"
    solver_issues = []

    if isinstance(item, GeneratedQCM):

        solver_result = solve_qcm(
            item,
            llm=solver_llm
        )

        comparison = compare_answers(
            item,
            solver_result
        )

        if comparison == "missing_information":

            solver_issues.append(
                DetectedIssue(
                    criterion="completeness",
                    severity="majeure",
                    description=(
                        "Le solveur ne dispose pas "
                        "des informations necessaires."
                    ),
                    suggestion=(
                        "Completer la question avec "
                        "toutes les donnees utiles."
                    )
                )
            )

        elif comparison == "ambiguous_question":

            solver_issues.append(
                DetectedIssue(
                    criterion="accuracy",
                    severity="majeure",
                    description=(
                        "Le solveur signale plusieurs "
                        "reponses possibles."
                    ),
                    suggestion=(
                        "Reformuler les propositions "
                        "pour obtenir une seule bonne reponse."
                    )
                )
            )

        elif comparison == "answer_mismatch":

            solver_issues.append(
                DetectedIssue(
                    criterion="accuracy",
                    severity="majeure",
                    description=(
                        "Desaccord entre le generateur "
                        "et le solveur independant."
                    ),
                    suggestion=(
                        "Verifier la question et le corrige "
                        "avant toute acceptation."
                    )
                )
            )

    solver_evidence = (
        solver_result.model_dump()
        if solver_result is not None
        else None
    )

    report = evaluate_content(
        item,
        chunk,
        iteration=iteration,
        llm=critic_llm,
        solver_evidence=solver_evidence
    )

    issues = merge_issues(
        deterministic_issues,
        solver_issues,
        report.evaluation.issues
    )

    blocking = any(
        issue.severity in ("majeure", "critique")
        for issue in issues
    )

    decision = (
        "needs_revision"
        if blocking or report.decision == "needs_revision"
        else "accepted_by_critic"
    )

    return HybridReview(
        content_id=content_id,
        critic_report=report,
        solver_result=solver_result,
        solver_comparison=comparison,
        deterministic_issues=deterministic_issues,
        final_issues=issues,
        decision=decision
    )
