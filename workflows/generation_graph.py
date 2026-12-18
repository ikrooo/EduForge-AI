"""Graphe de generation : il part de la selection d'un objectif.

L'analyse d'un support est faite une fois et enregistree ; chaque
generation reprend ensuite le graphe scientifique au noeud `select`,
avec les memes noeuds et les memes fonctions de routage que
`workflows.graph`.
"""

from langgraph.graph import END, START, StateGraph

from agents.schemas import LearningObjective
from workflows.nodes import (
    correct_node,
    evaluate_node,
    finalize_node,
    generate_node,
    select_node,
    verify_node
)
from workflows.routing import (
    route_after_correct,
    route_after_evaluate,
    route_after_generate,
    route_after_select,
    route_after_verify
)
from workflows.state import (
    ContentType,
    Difficulty,
    GraphState,
    create_initial_state
)


def build_generation_graph():

    builder = StateGraph(GraphState)

    builder.add_node("select", select_node)
    builder.add_node("generate", generate_node)
    builder.add_node("evaluate", evaluate_node)
    builder.add_node("verify", verify_node)
    builder.add_node("correct", correct_node)
    builder.add_node("finalize", finalize_node)

    builder.add_edge(START, "select")

    builder.add_conditional_edges(
        "select", route_after_select,
        {"generate": "generate", "finalize": "finalize"}
    )
    builder.add_conditional_edges(
        "generate", route_after_generate,
        {"evaluate": "evaluate", "finalize": "finalize"}
    )
    builder.add_conditional_edges(
        "evaluate", route_after_evaluate,
        {"verify": "verify", "finalize": "finalize"}
    )
    builder.add_conditional_edges(
        "verify", route_after_verify,
        {"correct": "correct", "finalize": "finalize"}
    )
    builder.add_conditional_edges(
        "correct", route_after_correct,
        {"evaluate": "evaluate", "finalize": "finalize"}
    )

    builder.add_edge("finalize", END)

    return builder.compile()


def create_generation_state(
    document_path: str,
    chunks: list[dict],
    analysis: dict,
    content_type: ContentType = "qcm",
    difficulty: Difficulty = "Intermédiaire",
    objective_index: int = 0,
    max_corrections: int = 2
) -> GraphState:
    """Etat initial, tel qu'il serait apres le noeud d'analyse."""

    state = create_initial_state(
        document_path=document_path,
        content_type=content_type,
        difficulty=difficulty,
        objective_index=objective_index,
        max_corrections=max_corrections
    )

    state.update(
        chunks=chunks,
        analysis=analysis,
        objectives=[
            LearningObjective.model_validate(objectif)
            for objectif in analysis["objectives"]
        ],
        status="analyzed",
        current_step="analyze"
    )

    return state


def recursion_limit(state: GraphState) -> int:
    """Meme marge que run_workflow."""

    return 25 + 3 * state["max_corrections"]


def run_generation(state: GraphState):

    return build_generation_graph().invoke(
        state, config={"recursion_limit": recursion_limit(state)}
    )
