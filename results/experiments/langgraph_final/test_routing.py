from types import SimpleNamespace

import pytest

from workflows.state import create_initial_state

from workflows.routing import (
    is_terminal,
    route_after_load,
    route_after_chunk,
    route_after_analyze,
    route_after_select,
    route_after_generate,
    route_after_evaluate,
    route_after_correct
)


@pytest.fixture
def state():

    return create_initial_state(
        document_path="data/courses/cours_reel.pdf",
        max_corrections=2
    )


# ==========================================
# TRANSITIONS NORMALES
# ==========================================

@pytest.mark.parametrize(
    "router,status,expected",
    [
        (
            route_after_load,
            "document_loaded",
            "chunk"
        ),
        (
            route_after_chunk,
            "document_chunked",
            "analyze"
        ),
        (
            route_after_analyze,
            "analyzed",
            "select"
        ),
        (
            route_after_select,
            "analyzed",
            "generate"
        ),
        (
            route_after_generate,
            "generated",
            "evaluate"
        )
    ]
)
def test_normal_routing(
    state, router, status, expected
):

    state["status"] = status

    assert router(state) == expected


# ==========================================
# GESTION DES ERREURS
# ==========================================

@pytest.mark.parametrize(
    "router",
    [
        route_after_load,
        route_after_chunk,
        route_after_analyze,
        route_after_select,
        route_after_generate,
        route_after_evaluate,
        route_after_correct
    ]
)
def test_failure_routing(state, router):

    state["status"] = "failed"

    assert router(state) == "finalize"


# ==========================================
# DECISIONS DU CRITIQUE
# ==========================================

def test_critic_acceptance(state):

    state["status"] = "evaluated"

    state["current_review"] = SimpleNamespace(
        decision="accepted_by_critic"
    )

    assert route_after_evaluate(state) == "finalize"


def test_revision_required(state):

    state["status"] = "evaluated"

    state["current_review"] = SimpleNamespace(
        decision="needs_revision"
    )

    assert route_after_evaluate(state) == "correct"


def test_max_corrections_reached(state):

    state["status"] = "evaluated"
    state["corrections"] = 2

    state["current_review"] = SimpleNamespace(
        decision="needs_revision"
    )

    assert route_after_evaluate(state) == "finalize"


def test_missing_review(state):

    state["status"] = "evaluated"

    assert route_after_evaluate(state) == "finalize"


# ==========================================
# RETOUR VERS LE CRITIQUE
# ==========================================

def test_successful_correction(state):

    state["status"] = "corrected"
    state["corrections"] = 1

    assert route_after_correct(state) == "evaluate"


def test_last_correction_is_evaluated(state):

    state["status"] = "corrected"
    state["corrections"] = 2

    assert route_after_correct(state) == "evaluate"


def test_repeated_content(state):

    state["status"] = "requires_human_review"
    state["stop_reason"] = "repeated_content"

    assert route_after_correct(state) == "finalize"


def test_invalid_correction_status(state):

    state["status"] = "generated"

    assert route_after_correct(state) == "finalize"


# ==========================================
# STATUTS TERMINAUX
# ==========================================

@pytest.mark.parametrize(
    "status",
    [
        "failed",
        "requires_human_review",
        "accepted_pending_verification"
    ]
)
def test_terminal_status(state, status):

    state["status"] = status

    assert is_terminal(state)


def test_non_terminal_status(state):

    state["status"] = "generated"

    assert not is_terminal(state)
