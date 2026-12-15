import json

from pathlib import Path
from unittest.mock import Mock

import pytest

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary
)

from agents.critic_schemas import HybridReview

from workflows.graph import run_workflow

import workflows.nodes as nodes


RESULTS = Path("results")

BASELINE = (
    RESULTS / "experiments" / "generator_final"
)

COURSE = "data/courses/cours_reel.pdf"


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


@pytest.fixture
def analysis():

    return load_json(
        RESULTS / "analysis_cours_reel.json"
    )


@pytest.fixture
def qcm():

    data = load_json(
        BASELINE / "generated_questions.json"
    )[1]

    data["content"].update({
        "question": """Quel message affiche ce programme Python ?
```python
note = 14
if note >= 16:
    print('Tres bien')
elif note >= 10:
    print('Admis')
else:
    print('Ajourne')
```""",
        "option_a": "Tres bien",
        "option_b": "Admis",
        "option_c": "Ajourne",
        "option_d": "Erreur",
        "correct_answer": "B",
        "explanation": (
            "14 est inferieur a 16 et superieur "
            "ou egal a 10. Le programme affiche Admis."
        )
    })

    return GeneratedQCM.model_validate(data)


@pytest.fixture
def review_template():

    return load_json(
        RESULTS / "hybrid_critic_reports.json"
    )[0]


def make_review(item, template, accepted, iteration):

    data = json.loads(json.dumps(template))

    content_id = getattr(
        item,
        "question_id",
        getattr(item, "summary_id", None)
    )

    decision = (
        "accepted_by_critic"
        if accepted
        else "needs_revision"
    )

    data["content_id"] = content_id
    data["decision"] = decision
    data["solver_result"] = None
    data["solver_comparison"] = "not_applicable"
    data["deterministic_issues"] = []

    report = data["critic_report"]

    report["content_id"] = content_id
    report["source_id"] = item.source_id
    report["iteration"] = iteration
    report["decision"] = decision

    if accepted:

        scores = {
            key: 10
            for key in report["evaluation"]["scores"]
        }

        report["evaluation"]["scores"] = scores
        report["evaluation"]["issues"] = []
        report["global_score"] = 100
        data["final_issues"] = []

    return HybridReview.model_validate(data)


@pytest.fixture
def mocked_agents(
    monkeypatch, analysis, qcm, review_template
):

    analyzer = Mock(return_value=analysis)

    generator = Mock(return_value=qcm)

    critic = Mock(
        side_effect=lambda item, chunk, iteration=1:
        make_review(
            item, review_template, True, iteration
        )
    )

    corrector = Mock()

    monkeypatch.setattr(
        nodes, "analyze_course", analyzer
    )

    monkeypatch.setattr(
        nodes, "generate_qcm", generator
    )

    monkeypatch.setattr(
        nodes, "evaluate_hybrid", critic
    )

    monkeypatch.setattr(
        nodes, "correct_content", corrector
    )

    return {
        "analyzer": analyzer,
        "generator": generator,
        "critic": critic,
        "corrector": corrector
    }


def execute(max_corrections=2, **kwargs):

    return run_workflow(
        document_path=COURSE,
        objective_index=1,
        max_corrections=max_corrections,
        **kwargs
    )


def modified_qcm(item, version):

    content = item.content.model_copy(
        update={
            "question": (
                f"Version {version} : "
                + item.content.question
            )
        }
    )

    return item.model_copy(
        update={"content": content}
    )


# ==========================================
# ACCEPTATION IMMEDIATE
# ==========================================

def test_immediate_acceptance(mocked_agents):

    result = execute()

    assert result["status"] == (
        "accepted_pending_verification"
    )

    assert result["evaluations"] == 1
    assert result["corrections"] == 0
    assert len(result["history"]) == 1

    assert result["final_verification_required"] is True

    mocked_agents["corrector"].assert_not_called()


# ==========================================
# CORRECTION REUSSIE
# ==========================================

def test_successful_revision(
    mocked_agents, qcm, review_template
):

    corrected = modified_qcm(qcm, 2)

    mocked_agents["critic"].side_effect = [
        make_review(qcm, review_template, False, 1),
        make_review(corrected, review_template, True, 2)
    ]

    mocked_agents["corrector"].return_value = corrected

    result = execute()

    assert result["status"] == (
        "accepted_pending_verification"
    )

    assert result["evaluations"] == 2
    assert result["corrections"] == 1
    assert len(result["history"]) == 2

    assert result["current_content"] == corrected

    assert result["initial_content"] == qcm


# ==========================================
# LIMITE DE CORRECTIONS
# ==========================================

def test_maximum_revisions(
    mocked_agents, qcm, review_template
):

    mocked_agents["critic"].side_effect = (
        lambda item, chunk, iteration=1:
        make_review(
            item, review_template, False, iteration
        )
    )

    mocked_agents["corrector"].side_effect = [
        modified_qcm(qcm, 2),
        modified_qcm(qcm, 3)
    ]

    result = execute(max_corrections=2)

    assert result["status"] == "requires_human_review"

    assert result["stop_reason"] == (
        "max_corrections_reached"
    )

    assert result["evaluations"] == 3
    assert result["corrections"] == 2
    assert len(result["history"]) == 3


# ==========================================
# CONTENU REPETE
# ==========================================

def test_repeated_revision(
    mocked_agents, qcm, review_template
):

    mocked_agents["critic"].side_effect = [
        make_review(qcm, review_template, False, 1)
    ]

    mocked_agents["corrector"].return_value = qcm

    result = execute()

    assert result["status"] == "requires_human_review"
    assert result["stop_reason"] == "repeated_content"
    assert result["corrections"] == 0


# ==========================================
# GESTION DES ERREURS
# ==========================================

@pytest.mark.parametrize(
    "agent,expected_reason,expected_status",
    [
        ("analyzer", "analyze_failed", "failed"),
        ("generator", "generate_failed", "failed"),
        (
            "critic",
            "evaluation_failed",
            "requires_human_review"
        )
    ]
)
def test_agent_failure(
    mocked_agents,
    agent,
    expected_reason,
    expected_status
):

    mocked_agents[agent].side_effect = RuntimeError(
        "Erreur simulee"
    )

    result = execute()

    assert result["status"] == expected_status
    assert result["stop_reason"] == expected_reason
    assert result["error"] is not None
    assert result["current_step"] == "finalize"


def test_correction_failure(
    mocked_agents, qcm, review_template
):

    mocked_agents["critic"].side_effect = [
        make_review(qcm, review_template, False, 1)
    ]

    mocked_agents["corrector"].side_effect = RuntimeError(
        "Correction impossible"
    )

    result = execute()

    assert result["status"] == "requires_human_review"
    assert result["stop_reason"] == "correction_failed"


def test_missing_document(mocked_agents):

    result = run_workflow(
        document_path="inexistant_test.pdf"
    )

    assert result["status"] == "failed"
    assert result["stop_reason"] == "load_failed"

    for agent in mocked_agents.values():
        agent.assert_not_called()


# ==========================================
# GENERATION MULTICONTENU
# ==========================================

@pytest.mark.parametrize(
    "kind",
    ["qcm", "theorique", "pratique", "fiche_revision"]
)
def test_content_types(
    monkeypatch,
    analysis,
    qcm,
    review_template,
    kind
):

    monkeypatch.setattr(
        nodes,
        "analyze_course",
        Mock(return_value=analysis)
    )

    if kind == "qcm":

        item = qcm
        function_name = "generate_qcm"

    elif kind in ("theorique", "pratique"):

        exercises = load_json(
            BASELINE / "generated_exercises.json"
        )

        item = GeneratedExercise.model_validate(
            next(
                e for e in exercises
                if e["question_type"] == kind
            )
        )

        function_name = "generate_exercise"

    else:

        item = GeneratedSummary.model_validate(
            load_json(
                BASELINE / "generated_summary.json"
            )
        )

        function_name = "generate_summary"

    generator = Mock(return_value=item)

    monkeypatch.setattr(
        nodes, function_name, generator
    )

    monkeypatch.setattr(
        nodes,
        "evaluate_hybrid",
        Mock(
            side_effect=lambda item, chunk, iteration=1:
            make_review(
                item, review_template, True, iteration
            )
        )
    )

    objective_index = next(
        index
        for index, objective in enumerate(
            analysis["objectives"]
        )
        if objective["source_id"] == item.source_id
        and objective["concept"] == item.concept
    )

    result = run_workflow(
        document_path=COURSE,
        content_type=kind,
        objective_index=objective_index
    )

    assert result["status"] == (
        "accepted_pending_verification"
    )

    assert result["current_content"] == item

    assert result["selected_chunk"]["chunk_id"] == (
        item.source_id
    )

    generator.assert_called_once()

    assert result["final_verification_required"] is True


@pytest.fixture(autouse=True)
def prevent_unmocked_correction(monkeypatch):

    def forbidden_call(*args, **kwargs):

        pytest.fail(
            "Appel non simule au correcteur LLM."
        )

    monkeypatch.setattr(
        nodes,
        "correct_content",
        forbidden_call
    )


# ==========================================
# VALIDATION SCIENTIFIQUE INDEPENDANTE
# ==========================================

def test_scientific_error_overrides_critic(
    mocked_agents, qcm
):

    wrong = qcm.model_copy(
        update={
            "content": qcm.content.model_copy(
                update={"correct_answer": "C"}
            )
        }
    )

    mocked_agents["generator"].return_value = wrong

    mocked_agents["corrector"].return_value = qcm

    result = execute()

    assert result["status"] == (
        "accepted_pending_verification"
    )

    assert result["evaluations"] == 2
    assert result["corrections"] == 1
    assert result["scientific_checks"] == 2

    history = result["scientific_history"]

    assert history[0]["report"]["status"] == "incorrect"
    assert history[1]["report"]["status"] == "verified"

    assert history[0]["report"]["computed_answer"] == "Admis"

    assert history[1]["report"]["matching_options"] == ["B"]

    assert history[0]["content_fingerprint"] != (
        history[1]["content_fingerprint"]
    )

    mocked_agents["corrector"].assert_called_once()

    args = mocked_agents["corrector"].call_args.args

    enriched_review = args[2]

    assert enriched_review.decision == "needs_revision"

    assert any(
        "incorrect" in issue.description
        for issue in enriched_review.final_issues
    )

    assert result["final_verification_required"] is True


def test_scientific_error_blocks_final_acceptance(
    mocked_agents, qcm
):

    wrong = qcm.model_copy(
        update={
            "content": qcm.content.model_copy(
                update={"correct_answer": "C"}
            )
        }
    )

    mocked_agents["generator"].return_value = wrong

    result = execute(max_corrections=0)

    assert result["status"] == "requires_human_review"

    assert result["stop_reason"] == (
        "max_corrections_reached"
    )

    assert result["evaluations"] == 1
    assert result["scientific_checks"] == 1
    assert result["corrections"] == 0

    assert result["scientific_report"].status == "incorrect"

    assert result["current_review"].decision == (
        "accepted_by_critic"
    )

    mocked_agents["corrector"].assert_not_called()


def test_scientific_report_renewed_after_correction(
    mocked_agents, qcm
):

    wrong = qcm.model_copy(
        update={
            "content": qcm.content.model_copy(
                update={"correct_answer": "A"}
            )
        }
    )

    mocked_agents["generator"].return_value = wrong
    mocked_agents["corrector"].return_value = qcm

    result = execute()

    history = result["scientific_history"]

    assert len(history) == 2

    assert history[0]["report"]["status"] == "incorrect"
    assert history[1]["report"]["status"] == "verified"

    assert history[-1]["content_fingerprint"] == (
        nodes.fingerprint(result["current_content"])
    )

    assert result["scientific_report"].model_dump(
        mode="json"
    ) == history[-1]["report"]

    assert result["scientific_checks"] == (
        result["evaluations"]
    )

    assert result["status"] == (
        "accepted_pending_verification"
    )
