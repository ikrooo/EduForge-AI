from agents.hybrid_critic import evaluate_hybrid
from agents.corrector import correct_content


MAX_CORRECTIONS = 2


def reflection_loop(
    item,
    chunk,
    max_corrections=MAX_CORRECTIONS,
    critic_llm=None,
    solver_llm=None,
    corrector_llm=None
):

    if not isinstance(max_corrections, int):
        raise ValueError("Limite de corrections invalide.")

    if max_corrections < 0:
        raise ValueError("Limite de corrections invalide.")

    current = item
    history = []
    seen = set()

    corrections = 0
    status = "requires_human_review"
    stop_reason = "max_corrections_reached"

    for iteration in range(1, max_corrections + 2):

        print(
            f"\n[REFLECTION] Evaluation {iteration}",
            flush=True
        )

        version = {
            "iteration": iteration,
            "content": current.model_dump(),
            "review": None
        }

        history.append(version)

        try:

            review = evaluate_hybrid(
                current,
                chunk,
                iteration=iteration,
                critic_llm=critic_llm,
                solver_llm=solver_llm
            )

        except Exception as error:

            version["error"] = str(error)
            stop_reason = "evaluation_failed"
            break

        version["review"] = review.model_dump()

        print(
            f"Score : "
            f"{review.critic_report.global_score}/100"
        )

        print(f"Decision : {review.decision}")

        print(
            f"Signalements : {len(review.final_issues)}"
        )

        if review.decision == "accepted_by_critic":

            status = "accepted_pending_verification"
            stop_reason = "critic_acceptance"
            break

        if corrections >= max_corrections:
            break

        seen.add(current.content.model_dump_json())

        print(
            "\n[REFLECTION] Correction du contenu...",
            flush=True
        )

        try:

            corrected = correct_content(
                current,
                chunk,
                review,
                llm=corrector_llm
            )

        except Exception as error:

            version["correction_error"] = str(error)
            stop_reason = "correction_failed"
            break

        signature = corrected.content.model_dump_json()

        if signature in seen:

            stop_reason = "repeated_content"
            break

        current = corrected
        corrections += 1

    return {
        "initial_content": item.model_dump(),
        "final_content": current.model_dump(),
        "history": history,
        "evaluations": len(history),
        "corrections": corrections,
        "status": status,
        "stop_reason": stop_reason,
        "final_verification_required": True
    }
