import pytest

from pydantic import ValidationError

from tools.verification_schemas import (
    SandboxLimits,
    StaticAnalysisResult,
    ExecutionResult,
    ScientificVerificationReport
)


@pytest.fixture
def valid_static_analysis():

    return StaticAnalysisResult(
        syntax_valid=True,
        security_passed=True
    )


@pytest.fixture
def valid_execution():

    return ExecutionResult(
        status="success",
        stdout="30\n",
        exit_code=0,
        duration_seconds=0.05,
        execution_performed=True,
        isolation_backend="bubblewrap",
        isolation_active=True
    )


def test_default_limits():

    limits = SandboxLimits()

    assert limits.timeout_seconds == 3
    assert limits.cpu_seconds == 2
    assert limits.memory_mb == 128


@pytest.mark.parametrize(
    "values",
    [
        {"timeout_seconds": 0},
        {"timeout_seconds": 100},
        {"memory_mb": 1},
        {"memory_mb": 4096},
        {"cpu_seconds": 0},
        {"max_output_bytes": 0},
        {"max_code_chars": 50000}
    ]
)
def test_invalid_limits(values):

    with pytest.raises(ValidationError):
        SandboxLimits(**values)


def test_valid_static_analysis(valid_static_analysis):

    assert valid_static_analysis.syntax_valid
    assert valid_static_analysis.security_passed


def test_invalid_syntax_cannot_pass_security():

    with pytest.raises(ValidationError):

        StaticAnalysisResult(
            syntax_valid=False,
            security_passed=True
        )


def test_critical_issue_blocks_static_acceptance():

    with pytest.raises(ValidationError):

        StaticAnalysisResult(
            syntax_valid=True,
            security_passed=True,
            issues=[{
                "category": "security",
                "severity": "critique",
                "message": "Operation interdite."
            }]
        )


def test_valid_execution(valid_execution):

    assert valid_execution.status == "success"
    assert valid_execution.stdout.strip() == "30"


def test_success_without_execution_rejected():

    with pytest.raises(ValidationError):

        ExecutionResult(
            status="success",
            execution_performed=False
        )


def test_success_without_isolation_rejected():

    with pytest.raises(ValidationError):

        ExecutionResult(
            status="success",
            exit_code=0,
            execution_performed=True,
            isolation_active=False
        )


def test_nonzero_exit_code_rejected():

    with pytest.raises(ValidationError):

        ExecutionResult(
            status="success",
            exit_code=1,
            execution_performed=True,
            isolation_backend="bubblewrap",
            isolation_active=True
        )


def test_valid_scientific_report(
    valid_execution,
    valid_static_analysis
):

    report = ScientificVerificationReport(
        content_id="EX-TEST",
        method="python",
        status="verified",
        expected_answer="30",
        computed_answer="30",
        static_analysis=valid_static_analysis,
        execution=valid_execution,
        explanation="Les resultats correspondent."
    )

    assert report.status == "verified"
    assert report.human_validation_required is True


def test_verified_without_execution_rejected(
    valid_static_analysis
):

    with pytest.raises(ValidationError):

        ScientificVerificationReport(
            content_id="EX-TEST",
            method="python",
            status="verified",
            expected_answer="30",
            computed_answer="30",
            static_analysis=valid_static_analysis,
            explanation="Execution absente."
        )


def test_multiple_matching_options_rejected(
    valid_execution,
    valid_static_analysis
):

    with pytest.raises(ValidationError):

        ScientificVerificationReport(
            content_id="QCM-TEST",
            method="python",
            status="verified",
            expected_answer="30",
            computed_answer="30",
            matching_options=["B", "D"],
            static_analysis=valid_static_analysis,
            execution=valid_execution,
            explanation="Plusieurs reponses possibles."
        )


def test_not_verifiable_report():

    report = ScientificVerificationReport(
        content_id="EX-THEORIQUE",
        method="none",
        status="not_verifiable",
        explanation="Verification humaine necessaire."
    )

    assert report.human_validation_required is True


def test_human_validation_cannot_be_disabled():

    with pytest.raises(ValidationError):

        ScientificVerificationReport(
            content_id="EX-TEST",
            method="none",
            status="not_verifiable",
            explanation="Verification necessaire.",
            human_validation_required=False
        )
