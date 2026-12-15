import json

from pathlib import Path

import pytest

from agents.generation_schemas import GeneratedQCM
from tools.qcm_verifier import verify_qcm
from tools.verification_schemas import SandboxLimits


@pytest.fixture
def qcm():

    data = json.loads(
        Path("results/generated_questions.json")
        .read_text(encoding="utf-8")
    )

    return GeneratedQCM.model_validate(data[1])


def modify_qcm(item, **changes):

    data = item.model_dump()
    data["content"].update(changes)

    return GeneratedQCM.model_validate(data)


@pytest.fixture
def valid_qcm(qcm):

    return modify_qcm(
        qcm,
        question=(
            "Quelle est la sortie du programme ?\n"
            "```python\n"
            "print(sum(range(2, 11, 2)))\n"
            "```"
        ),
        option_a="20",
        option_b="30",
        option_c="40",
        option_d="50",
        correct_answer="B"
    )


# ==========================================
# REPONSE CORRECTE
# ==========================================

def test_correct_answer(valid_qcm):

    report = verify_qcm(valid_qcm)

    assert report.status == "verified", report
    assert report.computed_answer == "30"
    assert report.matching_options == ["B"]
    assert report.execution.isolation_active
    assert report.human_validation_required is True


def test_equivalent_numeric_answer(valid_qcm):

    item = modify_qcm(
        valid_qcm,
        option_b="30.00"
    )

    report = verify_qcm(item)

    assert report.status == "verified"
    assert report.matching_options == ["B"]


# ==========================================
# REPONSE INCORRECTE
# ==========================================

def test_wrong_answer_letter(valid_qcm):

    item = modify_qcm(
        valid_qcm,
        correct_answer="A"
    )

    report = verify_qcm(item)

    assert report.status == "incorrect"
    assert report.matching_options == ["B"]
    assert report.expected_answer == "20"
    assert report.computed_answer == "30"


# ==========================================
# AMBIGUITE
# ==========================================

def test_multiple_equivalent_options(valid_qcm):

    item = modify_qcm(
        valid_qcm,
        option_d="30.0"
    )

    report = verify_qcm(item)

    assert report.status == "ambiguous"
    assert report.matching_options == ["B", "D"]


def test_no_matching_option(valid_qcm):

    item = modify_qcm(
        valid_qcm,
        option_b="35"
    )

    report = verify_qcm(item)

    assert report.status == "not_verifiable"
    assert report.matching_options == []


# ==========================================
# PROGRAMME ABSENT
# ==========================================

def test_real_incomplete_qcm(qcm):

    report = verify_qcm(qcm)

    assert report.status == "not_verifiable"
    assert report.execution is None


# ==========================================
# ERREURS DE PROGRAMMATION
# ==========================================

@pytest.mark.parametrize(
    "code,expected_status",
    [
        ("print(1 / 0)", "runtime_error"),
        ("print(note)", "runtime_error")
    ]
)
def test_runtime_errors(
    valid_qcm, code, expected_status
):

    item = modify_qcm(
        valid_qcm,
        question=(
            "Quelle est la sortie ?\n"
            f"```python\n{code}\n```"
        )
    )

    report = verify_qcm(item)

    assert report.status == "requires_human_review"
    assert report.execution.status == expected_status


def test_syntax_error(valid_qcm):

    item = modify_qcm(
        valid_qcm,
        question=(
            "Quelle est la sortie ?\n"
            "```python\nprint(\n```"
        )
    )

    report = verify_qcm(item)

    assert report.status == "requires_human_review"
    assert not report.static_analysis.syntax_valid


def test_security_rejection(valid_qcm):

    item = modify_qcm(
        valid_qcm,
        question=(
            "Quelle est la sortie ?\n"
            "```python\nimport os\n```"
        )
    )

    report = verify_qcm(item)

    assert report.status == "requires_human_review"
    assert report.execution is None


def test_missing_output(valid_qcm):

    item = modify_qcm(
        valid_qcm,
        question=(
            "Quelle est la sortie ?\n"
            "```python\nx = 30\n```"
        )
    )

    report = verify_qcm(item)

    assert report.status == "not_verifiable"


def test_timeout(valid_qcm):

    item = modify_qcm(
        valid_qcm,
        question=(
            "Quelle est la sortie ?\n"
            "```python\n"
            "while True:\n"
            "    pass\n"
            "```"
        )
    )

    report = verify_qcm(
        item,
        SandboxLimits(timeout_seconds=0.5)
    )

    assert report.status == "requires_human_review"
    assert report.execution.status == "timeout"


# ==========================================
# QCM REELS DES EXPERIENCES PRECEDENTES
# ==========================================

def test_real_reflection_qcm():

    data = json.loads(
        Path("results/reflection_qcm2.json")
        .read_text(encoding="utf-8")
    )

    item = GeneratedQCM.model_validate(
        data["final_content"]
    )

    report = verify_qcm(item)

    assert report.status == "requires_human_review"

    assert report.execution.status == "runtime_error"

    assert "NameError" in report.execution.stderr


def test_real_langgraph_qcm():

    data = json.loads(
        Path("results/langgraph_real_workflow.json")
        .read_text(encoding="utf-8")
    )

    item = GeneratedQCM.model_validate(
        data["workflow"]["current_content"]
    )

    report = verify_qcm(item)

    assert report.status == "not_verifiable"


def test_metadata_preserved(valid_qcm):

    before = valid_qcm.model_dump()

    verify_qcm(valid_qcm)

    assert valid_qcm.model_dump() == before
