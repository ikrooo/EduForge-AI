import pytest

from tools.static_analyzer import analyze_code
from tools.verification_schemas import SandboxLimits


# ==========================================
# PROGRAMMES PEDAGOGIQUES AUTORISES
# ==========================================

@pytest.mark.parametrize(
    "code",
    [
        "print(30)",

        "a = 2\nb = 4\nprint(a + b)",

        "total = 0\n"
        "for i in range(2, 11, 2):\n"
        "    total += i\n"
        "print(total)",

        "note = 14\n"
        "if note >= 16:\n"
        "    print('Tres bien')\n"
        "elif note >= 10:\n"
        "    print('Admis')\n"
        "else:\n"
        "    print('Ajourne')",

        "notes = [12, 15, 9]\n"
        "print(sum(notes) / len(notes))",

        "etudiant = {'nom': 'Sara', 'note': 15}\n"
        "print(etudiant['note'])",

        "def carre(x):\n"
        "    return x * x\n"
        "print(carre(5))",

        "i = 0\n"
        "while i < 3:\n"
        "    i += 1\n"
        "print(i)"
    ]
)
def test_allowed_programs(code):

    result = analyze_code(code)

    assert result.syntax_valid
    assert result.security_passed
    assert result.issues == []


# ==========================================
# INSTRUCTIONS INTERDITES
# ==========================================

@pytest.mark.parametrize(
    "code",
    [
        "import os",
        "from pathlib import Path",
        "import socket",
        "import subprocess",
        "open('test.txt')",
        "eval('2 + 2')",
        "exec('print(1)')",
        "compile('1', 'test', 'eval')",
        "__import__('math')",
        "globals()",
        "locals()",
        "getattr(1, 'real')",
        "value = (1).real",
        "class Example:\n    pass",
        "f = lambda x: x + 1"
    ]
)
def test_forbidden_programs(code):

    result = analyze_code(code)

    assert result.syntax_valid
    assert not result.security_passed
    assert len(result.issues) > 0


# ==========================================
# ERREURS SYNTAXIQUES
# ==========================================

@pytest.mark.parametrize(
    "code",
    [
        "if True print(1)",
        "print(",
        "for i in range(5)\n    print(i)"
    ]
)
def test_invalid_syntax(code):

    result = analyze_code(code)

    assert not result.syntax_valid
    assert not result.security_passed

    assert result.issues[0].category == "syntax"


# ==========================================
# LIMITES
# ==========================================

def test_empty_code():

    result = analyze_code(" ")

    assert not result.security_passed


def test_code_size_limit():

    limits = SandboxLimits(
        max_code_chars=100
    )

    result = analyze_code(
        "print(1)\n" * 50,
        limits
    )

    assert not result.security_passed

    assert result.issues[0].category == "resource"


def test_ast_complexity_limit():

    code = "x = 1\n" * 400

    result = analyze_code(code)

    assert not result.security_passed

    assert result.issues[0].category == "resource"


def test_infinite_loop_requires_runtime_protection():

    result = analyze_code(
        "while True:\n    pass"
    )

    assert result.syntax_valid
    assert result.security_passed

    # L'analyse AST seule ne garantit pas
    # la terminaison d'un programme.
    # Le timeout sera teste dans la sandbox.


def test_no_execution_during_analysis(capsys):

    result = analyze_code(
        "print('NE_DOIT_PAS_ETRE_EXECUTE')"
    )

    assert result.security_passed

    captured = capsys.readouterr()

    assert captured.out == ""


def test_private_identifier_rejected():

    result = analyze_code(
        "_variable = 12"
    )

    assert not result.security_passed
