from langgraph.graph import StateGraph, START, END

from workflows.state import (
    GraphState,
    ContentType,
    Difficulty,
    create_initial_state
)

from workflows.nodes import (
    load_node,
    chunk_node,
    analyze_node,
    select_node,
    generate_node,
    evaluate_node,
    verify_node,
    correct_node,
    finalize_node
)

from workflows.routing import (
    route_after_load,
    route_after_chunk,
    route_after_analyze,
    route_after_select,
    route_after_generate,
    route_after_evaluate,
    route_after_verify,
    route_after_correct
)


# ==================================================
# CONSTRUCTION DU GRAPHE SCIENTIFIQUE
# ==================================================

def build_graph():

    builder = StateGraph(GraphState)

    # Enregistrement des neuf noeuds

    builder.add_node("load", load_node)
    builder.add_node("chunk", chunk_node)
    builder.add_node("analyze", analyze_node)
    builder.add_node("select", select_node)
    builder.add_node("generate", generate_node)
    builder.add_node("evaluate", evaluate_node)
    builder.add_node("verify", verify_node)
    builder.add_node("correct", correct_node)
    builder.add_node("finalize", finalize_node)

    # Point d'entree

    builder.add_edge(START, "load")

    # Traitement documentaire

    builder.add_conditional_edges(
        "load",
        route_after_load,
        {
            "chunk": "chunk",
            "finalize": "finalize"
        }
    )

    builder.add_conditional_edges(
        "chunk",
        route_after_chunk,
        {
            "analyze": "analyze",
            "finalize": "finalize"
        }
    )

    # Analyse pedagogique

    builder.add_conditional_edges(
        "analyze",
        route_after_analyze,
        {
            "select": "select",
            "finalize": "finalize"
        }
    )

    builder.add_conditional_edges(
        "select",
        route_after_select,
        {
            "generate": "generate",
            "finalize": "finalize"
        }
    )

    # Generation

    builder.add_conditional_edges(
        "generate",
        route_after_generate,
        {
            "evaluate": "evaluate",
            "finalize": "finalize"
        }
    )

    # Critique pedagogique

    builder.add_conditional_edges(
        "evaluate",
        route_after_evaluate,
        {
            "verify": "verify",
            "finalize": "finalize"
        }
    )

    # Verification scientifique

    builder.add_conditional_edges(
        "verify",
        route_after_verify,
        {
            "correct": "correct",
            "finalize": "finalize"
        }
    )

    # Reflection Loop

    builder.add_conditional_edges(
        "correct",
        route_after_correct,
        {
            "evaluate": "evaluate",
            "finalize": "finalize"
        }
    )

    # Point de sortie

    builder.add_edge("finalize", END)

    return builder.compile()


# ==================================================
# EXECUTION DU WORKFLOW
# ==================================================

def run_workflow(
    document_path: str,
    content_type: ContentType = "qcm",
    difficulty: Difficulty = "Intermédiaire",
    objective_index: int = 0,
    max_corrections: int = 2
):

    state = create_initial_state(
        document_path=document_path,
        content_type=content_type,
        difficulty=difficulty,
        objective_index=objective_index,
        max_corrections=max_corrections
    )

    graph = build_graph()

    recursion_limit = 25 + 3 * max_corrections

    return graph.invoke(
        state,
        config={
            "recursion_limit": recursion_limit
        }
    )
