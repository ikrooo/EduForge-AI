import json

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from agents.critic_schemas import (
    CriticContent,
    CriticReport,
    HybridReview,
    SolverResult
)

from agents.critic import decide
from agents.solver import compare_answers
from agents.corrector import correct_content

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary
)

from tools.content_checks import check_content
from tools.content_normalizer import normalize_qcm

import workflows.reflection as reflection


BASELINE = Path(
    "results/experiments/generator_final"
)


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


@pytest.fixture
def qcm():

    return GeneratedQCM.model_validate(
        load_json(
            BASELINE / "generated_questions.json"
        )[1]
    )


@pytest.fixture
def fixed_qcm(qcm):

    data = qcm.model_dump()

    data["content"]["question"] = (
        "Quel message affiche ce programme ?\n"
        "note = 14\n"
        "if note >= 16:\n"
        "    print('Tres bien')\n"
        "elif note >= 10:\n"
        "    print('Admis')\n"
        "else:\n"
        "    print('Ajourné')"
    )

    data["content"]["correct_answer"] = "B"

    data["content"]["explanation"] = (
        "La note 14 est comprise entre 10 et 16. "
        "Le programme affiche Admis."
    )

    return GeneratedQCM.model_validate(data)


def make_review(item, accepted=False):

    content_id = getattr(
        item,
        "question_id",
        getattr(item, "summary_id", None)
    )

    evaluation = CriticContent.model_validate({
        "scores": {
            "accuracy": 10 if accepted else 8,
            "alignment": 10,
            "completeness": 10 if accepted else 3,
            "explanation": 10,
            "bloom": 10,
            "difficulty": 10
        },
        "issues": [] if accepted else [{
            "criterion": "completeness",
            "severity": "critique",
            "description": "Le contenu doit etre complete.",
            "suggestion": "Ajouter les informations utiles."
        }],
        "feedback": "Evaluation pedagogique simulee."
    })

    report = CriticReport(
        review_id="REV-TEST",
        content_id=content_id,
        evaluation=evaluation,
        global_score=evaluation.scores.weighted_score(),
        decision=decide(evaluation),
        source_id=item.source_id,
        iteration=1
    )

    return HybridReview(
        content_id=content_id,
        critic_report=report,
        solver_result=None,
        solver_comparison="not_applicable",
        deterministic_issues=[],
        final_issues=evaluation.issues,
        decision=report.decision
    )


# =====================================
# REGLES DE DECISION
# =====================================

def test_weighted_score(qcm):
    review = make_review(qcm, True)
    assert review.critic_report.global_score == 100


def test_accept_valid_content(qcm):
    review = make_review(qcm, True)
    assert review.decision == "accepted_by_critic"


def test_reject_incomplete_content(qcm):
    review = make_review(qcm)
    assert review.decision == "needs_revision"


def test_major_issue_blocks_high_score(qcm):

    evaluation = make_review(
        qcm, True
    ).critic_report.evaluation.model_dump()

    evaluation["issues"] = [{
        "criterion": "accuracy",
        "severity": "majeure",
        "description": "Une affirmation est incorrecte.",
        "suggestion": "Corriger cette affirmation."
    }]

    result = CriticContent.model_validate(
        evaluation
    )

    assert result.scores.weighted_score() == 100
    assert decide(result) == "needs_revision"


# =====================================
# CONTROLES DETERMINISTES
# =====================================

def test_missing_program(qcm):

    assert any(
        issue.severity == "critique"
        for issue in check_content(qcm)
    )


def test_complete_program(fixed_qcm):
    assert check_content(fixed_qcm) == []


# =====================================
# SOLVEUR INDEPENDANT
# =====================================

@pytest.mark.parametrize(
    "status,answer,expected",
    [
        ("solvable", "B", "answer_agreement"),
        ("solvable", "C", "answer_mismatch"),
        ("ambiguous", "NONE", "ambiguous_question"),
        (
            "insufficient_information",
            "NONE",
            "missing_information"
        )
    ]
)
def test_solver_comparison(
    qcm, status, answer, expected
):

    result = SolverResult(
        status=status,
        answer=answer,
        reasoning="Raisonnement simule pour le test."
    )

    assert compare_answers(qcm, result) == expected


# =====================================
# NORMALISATION
# =====================================

def test_remove_duplicate_options(fixed_qcm):

    content = fixed_qcm.content

    duplicate_block = "\n".join(
        f"{letter.upper()}. "
        f"{getattr(content, 'option_' + letter)}"
        for letter in "abcd"
    )

    duplicated = content.model_copy(
        update={
            "question": (
                content.question
                + "\n\n"
                + duplicate_block
            )
        }
    )

    assert normalize_qcm(duplicated) == content


def test_normalization_idempotence(fixed_qcm):

    content = normalize_qcm(fixed_qcm.content)

    assert normalize_qcm(content) == content


def test_normalization_preserves_answer(fixed_qcm):

    content = normalize_qcm(fixed_qcm.content)

    assert content.correct_answer == (
        fixed_qcm.content.correct_answer
    )

    assert content.explanation == (
        fixed_qcm.content.explanation
    )


# =====================================
# REFLECTION LOOP
# =====================================

def test_initial_acceptance(
    monkeypatch, fixed_qcm
):

    monkeypatch.setattr(
        reflection,
        "evaluate_hybrid",
        Mock(return_value=make_review(
            fixed_qcm, True
        ))
    )

    result = reflection.reflection_loop(
        fixed_qcm, {}
    )

    assert result["corrections"] == 0
    assert result["evaluations"] == 1
    assert result["status"] == (
        "accepted_pending_verification"
    )


def test_successful_correction(
    monkeypatch, qcm, fixed_qcm
):

    monkeypatch.setattr(
        reflection,
        "evaluate_hybrid",
        Mock(side_effect=[
            make_review(qcm),
            make_review(fixed_qcm, True)
        ])
    )

    monkeypatch.setattr(
        reflection,
        "correct_content",
        Mock(return_value=fixed_qcm)
    )

    result = reflection.reflection_loop(qcm, {})

    assert result["corrections"] == 1
    assert result["evaluations"] == 2
    assert result["status"] == (
        "accepted_pending_verification"
    )


def test_max_corrections(monkeypatch, qcm):

    monkeypatch.setattr(
        reflection,
        "evaluate_hybrid",
        Mock(return_value=make_review(qcm))
    )

    result = reflection.reflection_loop(
        qcm, {}, max_corrections=0
    )

    assert result["corrections"] == 0
    assert result["status"] == "requires_human_review"
    assert result["stop_reason"] == (
        "max_corrections_reached"
    )


def test_repeated_content(monkeypatch, qcm):

    monkeypatch.setattr(
        reflection,
        "evaluate_hybrid",
        Mock(return_value=make_review(qcm))
    )

    monkeypatch.setattr(
        reflection,
        "correct_content",
        Mock(return_value=qcm)
    )

    result = reflection.reflection_loop(qcm, {})

    assert result["stop_reason"] == "repeated_content"
    assert result["status"] == "requires_human_review"


def test_correction_failure(monkeypatch, qcm):

    monkeypatch.setattr(
        reflection,
        "evaluate_hybrid",
        Mock(return_value=make_review(qcm))
    )

    monkeypatch.setattr(
        reflection,
        "correct_content",
        Mock(side_effect=RuntimeError(
            "Erreur simulee"
        ))
    )

    result = reflection.reflection_loop(qcm, {})

    assert result["stop_reason"] == "correction_failed"
    assert result["status"] == "requires_human_review"


def test_evaluation_failure(monkeypatch, qcm):

    monkeypatch.setattr(
        reflection,
        "evaluate_hybrid",
        Mock(side_effect=RuntimeError(
            "Erreur simulee"
        ))
    )

    result = reflection.reflection_loop(qcm, {})

    assert result["stop_reason"] == "evaluation_failed"
    assert result["status"] == "requires_human_review"


# =====================================
# CORRECTEUR MULTICONTENU
# =====================================

@pytest.mark.parametrize(
    "kind",
    ["qcm", "theorique", "pratique", "fiche"]
)
def test_corrector_preserves_metadata(
    kind, qcm, fixed_qcm
):

    if kind == "qcm":

        item = qcm
        corrected = fixed_qcm.content.model_dump()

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

        corrected = item.content.model_dump()
        corrected["explanation"] += (
            " Explication complementaire."
        )

    else:

        item = GeneratedSummary.model_validate(
            load_json(
                BASELINE / "generated_summary.json"
            )
        )

        corrected = item.content.model_dump()
        corrected["takeaway"] += " Point essentiel."

    chunks = load_json(
        Path("results/real_course_chunks.json")
    )

    chunk = next(
        c for c in chunks
        if c["chunk_id"] == item.source_id
    )

    llm = Mock()
    model = Mock()

    llm.model_copy.return_value.bind.return_value = model

    model.invoke.return_value = SimpleNamespace(
        content=json.dumps(
            corrected,
            ensure_ascii=False
        )
    )

    result = correct_content(
        item,
        chunk,
        make_review(item),
        llm=llm
    )

    assert result.content != item.content
    assert result.source_id == item.source_id
    assert result.evidence == item.evidence
    assert result.status == "pending_review"

    assert result.model_dump(
        exclude={"content"}
    ) == item.model_dump(
        exclude={"content"}
    )
