from typing import Literal

from workflows.state import GraphState


TERMINAL_STATUSES = {
    "failed",
    "requires_human_review",
    "accepted_pending_verification"
}


def is_terminal(state: GraphState) -> bool:

    return state.get("status") in TERMINAL_STATUSES


# ==========================================
# TRANSITIONS DU TRAITEMENT DOCUMENTAIRE
# ==========================================

def route_after_load(
    state: GraphState
) -> Literal["chunk", "finalize"]:

    if is_terminal(state):
        return "finalize"

    return "chunk"


def route_after_chunk(
    state: GraphState
) -> Literal["analyze", "finalize"]:

    if is_terminal(state):
        return "finalize"

    return "analyze"


def route_after_analyze(
    state: GraphState
) -> Literal["select", "finalize"]:

    if is_terminal(state):
        return "finalize"

    return "select"


def route_after_select(
    state: GraphState
) -> Literal["generate", "finalize"]:

    if is_terminal(state):
        return "finalize"

    return "generate"


def route_after_generate(
    state: GraphState
) -> Literal["evaluate", "finalize"]:

    if is_terminal(state):
        return "finalize"

    return "evaluate"


# ==========================================
# TRANSITIONS DE LA REFLECTION LOOP
# ==========================================

def route_after_evaluate(
    state: GraphState
) -> Literal["verify", "finalize"]:

    if is_terminal(state):
        return "finalize"

    if state.get("current_review") is None:
        return "finalize"

    return "verify"


def route_after_verify(
    state: GraphState
) -> Literal["correct", "finalize"]:

    if is_terminal(state):
        return "finalize"

    review = state.get("current_review")
    report = state.get("scientific_report")

    if review is None or report is None:
        return "finalize"

    # Une panne technique du backend ne doit pas
    # provoquer une regeneration inutile du contenu.

    if (
        report.execution is not None
        and report.execution.status in (
            "isolation_unavailable",
            "internal_error"
        )
    ):
        return "finalize"

    if (
        review.decision == "accepted_by_critic"
        and report.status in (
            "verified",
            "not_applicable"
        )
    ):
        return "finalize"

    if state["corrections"] >= state["max_corrections"]:
        return "finalize"

    return "correct"


def route_after_correct(
    state: GraphState
) -> Literal["evaluate", "finalize"]:

    if is_terminal(state):
        return "finalize"

    if state.get("status") != "corrected":
        return "finalize"

    return "evaluate"
