"""Graphe de generation : depart a la selection, analyse deja faite."""

import pytest

from tests.test_graph_integration import (  # noqa: F401 (fixtures)
    COURSE,
    analysis,
    execute,
    make_review,
    mocked_agents,
    modified_qcm,
    qcm,
    review_template
)
from tools.chunker import chunk_document
from tools.document_loader import load_document
from workflows.generation_graph import (
    build_generation_graph,
    create_generation_state,
    run_generation
)


def etat(analysis, **options):

    return create_generation_state(
        document_path=COURSE,
        chunks=chunk_document(load_document(COURSE)),
        analysis=analysis,
        objective_index=options.pop("objective_index", 1),
        **options
    )


def test_noeuds_du_graphe():

    noeuds = set(build_generation_graph().get_graph().nodes)

    assert noeuds == {
        "__start__", "select", "generate", "evaluate", "verify",
        "correct", "finalize", "__end__"
    }


@pytest.mark.parametrize("decisions", [
    [True],
    [False, True],
    [False, False, False]
])
def test_graphe_equivalent(
    mocked_agents, analysis, review_template, decisions
):
    """Memes agents simules : meme issue que run_workflow."""

    mocked_agents["critic"].side_effect = (
        lambda item, chunk, iteration=1: make_review(
            item, review_template,
            decisions[min(iteration, len(decisions)) - 1], iteration
        )
    )
    mocked_agents["corrector"].side_effect = (
        lambda item, *args, **kwargs: modified_qcm(
            item, len(item.content.question)
        )
    )

    reference = execute()
    resultat = run_generation(etat(analysis))

    assert resultat["status"] == reference["status"]
    assert resultat["stop_reason"] == reference["stop_reason"]
    assert resultat["evaluations"] == reference["evaluations"]
    assert resultat["corrections"] == reference["corrections"]

    # L'analyse n'est faite que par run_workflow.
    assert mocked_agents["analyzer"].call_count == 1


def test_objectif_inexistant(mocked_agents, analysis):

    resultat = run_generation(etat(analysis, objective_index=99))

    assert resultat["status"] == "failed"
    assert resultat["stop_reason"] == "select_failed"
    mocked_agents["generator"].assert_not_called()


def test_etat_valide(analysis):

    with pytest.raises(ValueError):
        etat(analysis, content_type="poeme")

    assert etat(analysis)["status"] == "analyzed"
