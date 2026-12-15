import json

from pathlib import Path

import pytest

from agents.critic_schemas import HybridReview

from agents.generation_schemas import GeneratedQCM

from tools.verification_schemas import (
    ScientificVerificationReport
)

from tools.scientific_feedback import (
    scientific_feedback,
    enrich_review
)

from tools.qcm_verifier import verify_qcm


@pytest.fixture
def review():

    data = json.loads(
        Path("results/hybrid_critic_reports.json")
        .read_text(encoding="utf-8")
    )

    return HybridReview.model_validate(data[0])


def make_report(content_id, status):

    return ScientificVerificationReport(
        content_id=content_id,
        method="none",
        status=status,
        explanation="Verification scientifique de test."
    )


@pytest.mark.parametrize(
    "status",
    [
        "incorrect",
        "ambiguous",
        "not_verifiable",
        "requires_human_review"
    ]
)
def test_blocking_feedback(status):

    report = make_report("QCM-TEST", status)

    feedback = scientific_feedback(report)

    assert len(feedback) == 1
    assert feedback[0].severity == "majeure"
    assert status in feedback[0].description


def test_not_applicable_feedback():

    report = make_report(
        "EX-TEST",
        "not_applicable"
    )

    assert scientific_feedback(report) == []


def test_enrich_review(review):

    report = make_report(
        review.content_id,
        "incorrect"
    )

    enriched = enrich_review(review, report)

    assert enriched.decision == "needs_revision"

    assert len(enriched.final_issues) == (
        len(review.final_issues) + 1
    )


def test_original_review_preserved(review):

    before = review.model_dump()

    report = make_report(
        review.content_id,
        "incorrect"
    )

    enrich_review(review, report)

    assert review.model_dump() == before


def test_original_score_preserved(review):

    report = make_report(
        review.content_id,
        "incorrect"
    )

    enriched = enrich_review(review, report)

    assert enriched.critic_report == review.critic_report


def test_different_content_rejected(review):

    report = make_report(
        "OTHER-CONTENT",
        "incorrect"
    )

    with pytest.raises(ValueError):
        enrich_review(review, report)


def test_real_runtime_feedback():

    data = json.loads(
        Path("results/reflection_qcm2.json")
        .read_text(encoding="utf-8")
    )

    item = GeneratedQCM.model_validate(
        data["final_content"]
    )

    report = verify_qcm(item)

    feedback = scientific_feedback(report)

    assert report.status == "requires_human_review"

    assert len(feedback) == 1

    assert "runtime_error" in feedback[0].description

    assert "NameError" in feedback[0].description
