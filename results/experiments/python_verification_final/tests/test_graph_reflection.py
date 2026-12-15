import json

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from agents.generation_schemas import GeneratedQCM

from workflows.state import create_initial_state

import workflows.nodes as nodes


@pytest.fixture
def state():

    return create_initial_state(
        document_path="data/courses/cours_reel.pdf",
        max_corrections=2
    )


@pytest.fixture
def qcm():

    data = json.loads(
        Path("results/generated_questions.json")
        .read_text(encoding="utf-8")
    )

    return GeneratedQCM.model_validate(data[1])


# ==========================================
# LIMITE DE CORRECTIONS
# ==========================================

def test_correction_limit(state, monkeypatch):

    state["corrections"] = 2

    corrector = Mock()

    monkeypatch.setattr(
        nodes,
        "correct_content",
        corrector
    )

    result = nodes.correct_node(state)

    assert result["status"] == "requires_human_review"
    assert result["stop_reason"] == "max_corrections_reached"

    corrector.assert_not_called()


# ==========================================
# INVALIDATION DE L'ANCIENNE EVALUATION
# ==========================================

def test_review_reset(state, qcm, monkeypatch):

    state["current_content"] = qcm
    state["selected_chunk"] = {}
    state["current_review"] = SimpleNamespace(
        decision="needs_revision"
    )

    state["seen_contents"] = [
        nodes.fingerprint(qcm)
    ]

    corrected = qcm.model_copy(
        update={
            "content": qcm.content.model_copy(
                update={
                    "question": (
                        "Quel message affiche le programme "
                        "pour une note de 14 ?"
                    )
                }
            )
        }
    )

    monkeypatch.setattr(
        nodes,
        "correct_content",
        Mock(return_value=corrected)
    )

    result = nodes.correct_node(state)

    assert result["status"] == "corrected"
    assert result["current_review"] is None
    assert result["corrections"] == 1


# ==========================================
# CONTENU REPETE
# ==========================================

def test_repeated_content_detection(
    state, qcm, monkeypatch
):

    state["current_content"] = qcm
    state["selected_chunk"] = {}
    state["current_review"] = SimpleNamespace(
        decision="needs_revision"
    )

    state["seen_contents"] = [
        nodes.fingerprint(qcm)
    ]

    monkeypatch.setattr(
        nodes,
        "correct_content",
        Mock(return_value=qcm)
    )

    result = nodes.correct_node(state)

    assert result["status"] == "requires_human_review"
    assert result["stop_reason"] == "repeated_content"


# ==========================================
# ACCEPTATION FINALE
# ==========================================

def test_unevaluated_content_not_accepted(state):

    state["status"] = "corrected"

    state["current_review"] = SimpleNamespace(
        decision="accepted_by_critic"
    )

    result = nodes.finalize_node(state)

    assert result["status"] == "requires_human_review"

    assert result["final_verification_required"] is True


def test_critic_alone_cannot_accept(state):

    state["status"] = "evaluated"

    state["current_review"] = SimpleNamespace(
        decision="accepted_by_critic"
    )

    result = nodes.finalize_node(state)

    assert result["status"] == (
        "requires_human_review"
    )

    assert result["final_verification_required"] is True


from tools.verification_schemas import (
    ScientificVerificationReport
)


def prepare_scientific_state(state, qcm):

    state["current_content"] = qcm

    state["status"] = "scientifically_checked"

    state["current_review"] = SimpleNamespace(
        decision="accepted_by_critic"
    )

    state["scientific_report"] = ScientificVerificationReport(
        content_id=qcm.question_id,
        method="none",
        status="not_applicable",
        explanation="Question theorique simulee."
    )

    state["scientific_history"] = [
        {
            "content_fingerprint": nodes.fingerprint(qcm),
            "report": state["scientific_report"].model_dump()
        }
    ]


def test_combined_acceptance(state, qcm):

    prepare_scientific_state(state, qcm)

    result = nodes.finalize_node(state)

    assert result["status"] == "accepted_pending_verification"
    assert result["stop_reason"] == "combined_acceptance"
    assert result["final_verification_required"] is True


def test_stale_scientific_report_rejected(state, qcm):

    prepare_scientific_state(state, qcm)

    state["scientific_history"][-1][
        "content_fingerprint"
    ] = "obsolete"

    result = nodes.finalize_node(state)

    assert result["status"] == "requires_human_review"


def test_scientific_error_blocks_acceptance(state, qcm):

    prepare_scientific_state(state, qcm)

    state["scientific_report"] = ScientificVerificationReport(
        content_id=qcm.question_id,
        method="none",
        status="incorrect",
        explanation="Incoherence scientifique simulee."
    )

    result = nodes.finalize_node(state)

    assert result["status"] == "requires_human_review"
