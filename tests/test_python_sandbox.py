import pytest

from unittest.mock import Mock

from tools.python_sandbox import execute_python
from tools.verification_schemas import SandboxLimits

import tools.python_sandbox as sandbox


@pytest.mark.parametrize(
    "code,expected",
    [
        ("print(2 + 4)", "6"),

        (
            "total = 0\n"
            "for i in range(2, 11, 2):\n"
            "    total += i\n"
            "print(total)",
            "30"
        ),

        (
            "note = 14\n"
            "if note >= 16:\n"
            "    print('Tres bien')\n"
            "elif note >= 10:\n"
            "    print('Admis')\n"
            "else:\n"
            "    print('Ajourne')",
            "Admis"
        ),

        (
            "def carre(x):\n"
            "    return x * x\n"
            "print(carre(5))",
            "25"
        ),

        (
            "notes = [12, 15, 9]\n"
            "print(sum(notes) / len(notes))",
            "12.0"
        )
    ]
)
def test_valid_execution(code, expected):

    result = execute_python(code)

    assert result.status == "success", result
    assert result.stdout.strip() == expected
    assert result.exit_code == 0
    assert result.execution_performed
    assert result.isolation_active


@pytest.mark.parametrize(
    "code",
    [
        "import os",
        "open('test.txt')",
        "eval('2+2')",
        "import socket",
        "import subprocess"
    ]
)
def test_security_rejection(code, monkeypatch):

    process = Mock()

    monkeypatch.setattr(
        sandbox.subprocess,
        "Popen",
        process
    )

    result = execute_python(code)

    assert result.status == "security_rejected"
    assert not result.execution_performed

    process.assert_not_called()


def test_syntax_error():

    result = execute_python("print(")

    assert result.status == "syntax_error"
    assert not result.execution_performed


def test_runtime_error():

    result = execute_python("print(1 / 0)")

    assert result.status == "runtime_error", result
    assert "ZeroDivisionError" in result.stderr


def test_undefined_variable():

    result = execute_python("print(note)")

    assert result.status == "runtime_error", result
    assert "NameError" in result.stderr


def test_timeout():

    limits = SandboxLimits(
        timeout_seconds=0.5
    )

    result = execute_python(
        "while True:\n    pass",
        limits
    )

    assert result.status == "timeout", result


def test_memory_limit():

    result = execute_python(
        "values = [0] * 50000000"
    )

    assert result.status == "resource_limit", result


def test_output_limit():

    limits = SandboxLimits(
        max_output_bytes=512
    )

    result = execute_python(
        "print('A' * 10000)",
        limits
    )

    assert result.status == "resource_limit", result

    assert len(
        result.stdout.encode("utf-8")
    ) <= 512


def test_missing_backend(monkeypatch):

    monkeypatch.setattr(
        sandbox.os.path,
        "isfile",
        lambda path: False
    )

    process = Mock()

    monkeypatch.setattr(
        sandbox.subprocess,
        "Popen",
        process
    )

    result = execute_python("print(30)")

    assert result.status == "isolation_unavailable"
    assert not result.execution_performed

    process.assert_not_called()
