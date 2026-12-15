from unittest.mock import Mock

from agents.generation_schemas import GeneratedQCM

from workflows.nodes import fingerprint

from tests.test_graph_integration import (
    analysis,
    qcm,
    review_template,
    mocked_agents,
    execute
)

from tests.test_math_verification_isolation import (
    make_qcm
)


def test_math_immediate_acceptance(mocked_agents):

    item = make_qcm()

    mocked_agents["generator"].return_value = item

    result = execute(max_corrections=2)

    assert result["status"] == "accepted_pending_verification"
    assert result["scientific_report"].method == "sympy"
    assert result["scientific_report"].status == "verified"
    assert result["scientific_report"].computed_answer == "14"

    assert result["scientific_checks"] == 1
    assert result["evaluations"] == 1
    assert result["corrections"] == 0

    assert result["final_verification_required"] is True

    mocked_agents["corrector"].assert_not_called()


def test_math_error_blocks_acceptance(mocked_agents):

    item = make_qcm(correct="A")

    mocked_agents["generator"].return_value = item

    result = execute(max_corrections=0)

    assert result["status"] == "requires_human_review"
    assert result["scientific_report"].method == "sympy"
    assert result["scientific_report"].status == "incorrect"
    assert result["stop_reason"] == "max_corrections_reached"

    assert result["scientific_checks"] == 1
    assert result["corrections"] == 0

    mocked_agents["corrector"].assert_not_called()


def test_math_successful_correction(mocked_agents):

    initial = make_qcm(correct="A")

    data = initial.model_dump()
    data["content"]["correct_answer"] = "B"

    corrected = GeneratedQCM.model_validate(data)

    mocked_agents["generator"].return_value = initial
    mocked_agents["corrector"].return_value = corrected

    result = execute(max_corrections=2)

    assert result["status"] == "accepted_pending_verification"

    assert result["corrections"] == 1
    assert result["evaluations"] == 2
    assert result["scientific_checks"] == 2

    assert result["initial_content"] == initial
    assert result["current_content"] == corrected

    history = result["scientific_history"]

    assert history[0]["report"]["status"] == "incorrect"
    assert history[1]["report"]["status"] == "verified"

    assert history[0]["content_fingerprint"] == fingerprint(initial)
    assert history[1]["content_fingerprint"] == fingerprint(corrected)

    assert result["scientific_report"].computed_answer == "14"

    mocked_agents["corrector"].assert_called_once()


def test_math_feedback_reaches_corrector(mocked_agents):

    initial = make_qcm(correct="A")

    data = initial.model_dump()
    data["content"]["correct_answer"] = "B"

    corrected = GeneratedQCM.model_validate(data)

    mocked_agents["generator"].return_value = initial
    mocked_agents["corrector"].return_value = corrected

    result = execute(max_corrections=1)

    assert result["status"] == "accepted_pending_verification"

    args = mocked_agents["corrector"].call_args.args

    review = args[2]

    assert review.decision == "needs_revision"

    descriptions = [
        issue.description
        for issue in review.final_issues
    ]

    assert any(
        "Statut scientifique : incorrect" in description
        for description in descriptions
    )

    assert any(
        "Resultat calcule : 14" in description
        for description in descriptions
    )


def test_math_ambiguous_question(mocked_agents):

    item = make_qcm(
        expression="1/3+1/6",
        options=["1/3", "1/2", "0.5", "2/3"]
    )

    mocked_agents["generator"].return_value = item

    result = execute(max_corrections=0)

    assert result["status"] == "requires_human_review"
    assert result["scientific_report"].status == "ambiguous"

    assert result["scientific_report"].matching_options == [
        "B", "C"
    ]


def test_math_restricted_domain(mocked_agents):

    item = make_qcm(expression="x/x")

    mocked_agents["generator"].return_value = item

    result = execute(max_corrections=0)

    assert result["status"] == "requires_human_review"
    assert result["scientific_report"].method == "sympy"
    assert result["scientific_report"].status == "not_verifiable"


def test_math_repeated_correction(mocked_agents):

    item = make_qcm(correct="A")

    mocked_agents["generator"].return_value = item
    mocked_agents["corrector"].return_value = item

    result = execute(max_corrections=2)

    assert result["status"] == "requires_human_review"
    assert result["stop_reason"] == "repeated_content"

    assert result["scientific_checks"] == 1
    assert result["corrections"] == 0


def test_math_conflicting_statement(mocked_agents):

    item = make_qcm()

    data = item.model_dump()

    data["content"]["question"] = (
        "Calculer 3+3.\n"
        "```math\n"
        '{"operation":"calculate","expression":"2+2"}'
        "\n```"
    )

    item = GeneratedQCM.model_validate(data)

    mocked_agents["generator"].return_value = item

    result = execute(max_corrections=0)

    assert result["status"] == "requires_human_review"
    assert result["scientific_report"].method == "sympy"

    assert result["scientific_report"].status == (
        "requires_human_review"
    )
