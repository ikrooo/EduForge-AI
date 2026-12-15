import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone

from workflows.state import GraphState

from tools.document_loader import load_document
from tools.chunker import chunk_document

from agents.analyst import analyze_course
from agents.schemas import LearningObjective

from agents.generator import (
    generate_qcm,
    generate_exercise,
    generate_summary
)

from agents.hybrid_critic import evaluate_hybrid
from agents.corrector import correct_content


# ==================================================
# FONCTIONS UTILITAIRES
# ==================================================

def add_event(state, agent, message):

    event = {
        "agent": agent,
        "message": message,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }

    print(f"[{agent.upper()}] {message}", flush=True)

    return state.get("events", []) + [event]


def fail_node(state, step, error):

    return {
        "status": "failed",
        "current_step": step,
        "error": str(error),
        "stop_reason": f"{step}_failed",
        "events": add_event(
            state, step, f"Erreur : {error}"
        )
    }


def fingerprint(item):

    payload = json.dumps(
        item.content.model_dump(),
        ensure_ascii=False,
        sort_keys=True
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()


# ==================================================
# NOEUD 1 : CHARGEMENT DU DOCUMENT
# ==================================================

def load_node(state: GraphState):

    try:

        path = Path(state["document_path"])

        if not path.is_file():
            raise FileNotFoundError(
                f"Document introuvable : {path}"
            )

        document = load_document(path)

        return {
            "document": document,
            "sections": document["sections"],
            "status": "document_loaded",
            "current_step": "load",
            "events": add_event(
                state,
                "load",
                f"{document['filename']} charge : "
                f"{len(document['sections'])} sections"
            )
        }

    except Exception as error:
        return fail_node(state, "load", error)


# ==================================================
# NOEUD 2 : DECOUPAGE
# ==================================================

def chunk_node(state: GraphState):

    try:

        chunks = chunk_document(
            state["document"],
            chunk_size=250,
            overlap=40
        )

        if not chunks:
            raise ValueError("Aucun passage disponible.")

        return {
            "chunks": chunks,
            "status": "document_chunked",
            "current_step": "chunk",
            "events": add_event(
                state,
                "chunk",
                f"{len(chunks)} passages disponibles"
            )
        }

    except Exception as error:
        return fail_node(state, "chunk", error)


# ==================================================
# NOEUD 3 : ANALYSE PEDAGOGIQUE
# ==================================================

def analyze_node(state: GraphState):

    try:

        analysis = analyze_course(
            state["chunks"],
            batch_size=1
        )

        if hasattr(analysis, "model_dump"):
            analysis = analysis.model_dump()

        if not isinstance(analysis, dict):
            raise TypeError(
                "Format d'analyse inattendu."
            )

        objectives = [
            LearningObjective.model_validate(obj)
            for obj in analysis["objectives"]
        ]

        if not objectives:
            raise ValueError(
                "Aucun objectif pedagogique disponible."
            )

        return {
            "analysis": analysis,
            "objectives": objectives,
            "status": "analyzed",
            "current_step": "analyze",
            "events": add_event(
                state,
                "analyst",
                f"{len(objectives)} objectifs identifies"
            )
        }

    except Exception as error:
        return fail_node(state, "analyze", error)


# ==================================================
# NOEUD 4 : SELECTION DE L'OBJECTIF
# ==================================================

def select_node(state: GraphState):

    try:

        index = state["objective_index"]
        objectives = state["objectives"]

        if index >= len(objectives):
            raise IndexError(
                f"Objectif {index} indisponible. "
                f"Nombre d'objectifs : {len(objectives)}"
            )

        objective = LearningObjective.model_validate(
            objectives[index]
        )

        chunk = next(
            (
                c for c in state["chunks"]
                if c["chunk_id"] == objective.source_id
            ),
            None
        )

        if chunk is None:
            raise ValueError(
                "Passage source introuvable."
            )

        return {
            "selected_objective": objective,
            "selected_chunk": chunk,
            "current_step": "select",
            "events": add_event(
                state,
                "selection",
                f"Objectif : {objective.concept} | "
                f"Bloom : {objective.bloom_level}"
            )
        }

    except Exception as error:
        return fail_node(state, "select", error)


# ==================================================
# NOEUD 5 : GENERATION
# ==================================================

def generate_node(state: GraphState):

    try:

        objective = state["selected_objective"]
        chunk = state["selected_chunk"]

        kind = state["content_type"]
        difficulty = state["difficulty"]

        if kind == "qcm":

            item = generate_qcm(
                objective,
                chunk,
                difficulty=difficulty
            )

        elif kind in ("theorique", "pratique"):

            item = generate_exercise(
                objective,
                chunk,
                exercise_type=kind,
                difficulty=difficulty
            )

        elif kind == "fiche_revision":

            item = generate_summary(
                objective,
                chunk
            )

        else:
            raise ValueError(
                f"Type de contenu invalide : {kind}"
            )

        return {
            "initial_content": item,
            "current_content": item,
            "seen_contents": [fingerprint(item)],
            "status": "generated",
            "current_step": "generate",
            "events": add_event(
                state,
                "generator",
                f"Contenu genere : {kind}"
            )
        }

    except Exception as error:
        return fail_node(state, "generate", error)


# ==================================================
# NOEUD 6 : EVALUATION HYBRIDE
# ==================================================

def evaluate_node(state: GraphState):

    try:

        item = state["current_content"]
        chunk = state["selected_chunk"]

        iteration = state["evaluations"] + 1

        review = evaluate_hybrid(
            item,
            chunk,
            iteration=iteration
        )

        history = state["history"] + [
            {
                "iteration": iteration,
                "content": item.model_dump(),
                "review": review.model_dump()
            }
        ]

        return {
            "current_review": review,
            "evaluations": iteration,
            "history": history,
            "status": "evaluated",
            "current_step": "evaluate",
            "events": add_event(
                state,
                "critic",
                f"Iteration {iteration} | "
                f"Score : "
                f"{review.critic_report.global_score}/100 | "
                f"Decision : {review.decision}"
            )
        }

    except Exception as error:

        return {
            "status": "requires_human_review",
            "current_step": "evaluate",
            "error": str(error),
            "stop_reason": "evaluation_failed",
            "events": add_event(
                state,
                "critic",
                f"Evaluation impossible : {error}"
            )
        }


# ==================================================
# NOEUD 7 : CORRECTION
# ==================================================

def correct_node(state: GraphState):

    try:

        if state["corrections"] >= state["max_corrections"]:

            return {
                "status": "requires_human_review",
                "current_step": "correct",
                "stop_reason": "max_corrections_reached",
                "events": add_event(
                    state,
                    "corrector",
                    "Limite de corrections atteinte"
                )
            }

        corrected = correct_content(
            state["current_content"],
            state["selected_chunk"],
            state["current_review"]
        )

        signature = fingerprint(corrected)

        if signature in state["seen_contents"]:

            return {
                "status": "requires_human_review",
                "current_step": "correct",
                "stop_reason": "repeated_content",
                "events": add_event(
                    state,
                    "corrector",
                    "Contenu deja rencontre. Arret."
                )
            }

        count = state["corrections"] + 1

        return {
            "current_content": corrected,
            "current_review": None,
            "corrections": count,
            "seen_contents": (
                state["seen_contents"] + [signature]
            ),
            "status": "corrected",
            "current_step": "correct",
            "events": add_event(
                state,
                "corrector",
                f"Correction {count} effectuee"
            )
        }

    except Exception as error:

        return {
            "status": "requires_human_review",
            "current_step": "correct",
            "error": str(error),
            "stop_reason": "correction_failed",
            "events": add_event(
                state,
                "corrector",
                f"Correction impossible : {error}"
            )
        }


# ==================================================
# NOEUD 8 : FINALISATION
# ==================================================

def finalize_node(state: GraphState):

    status = state["status"]
    reason = state.get("stop_reason", "")
    review = state.get("current_review")

    if status in ("failed", "requires_human_review"):
        pass

    elif (
        status == "evaluated"
        and review is not None
        and review.decision == "accepted_by_critic"
    ):

        status = "accepted_pending_verification"
        reason = "critic_acceptance"

    elif state["corrections"] >= state["max_corrections"]:

        status = "requires_human_review"
        reason = "max_corrections_reached"

    else:

        status = "requires_human_review"
        reason = "verification_required"

    return {
        "status": status,
        "stop_reason": reason,
        "current_step": "finalize",
        "final_verification_required": True,
        "events": add_event(
            state,
            "workflow",
            f"Fin du traitement : {status}"
        )
    }
