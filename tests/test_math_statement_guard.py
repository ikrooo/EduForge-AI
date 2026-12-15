import pytest

from tools.math_statement_guard import (
    check_math_statement,
    CANONICAL_INTRODUCTION
)


BLOCK = (
    "```math\n"
    '{"operation":"calculate","expression":"2+2"}'
    "\n```"
)


def test_canonical_statement():

    statement = (
        CANONICAL_INTRODUCTION
        + "\n\n"
        + BLOCK
    )

    assert check_math_statement(statement).allowed


@pytest.mark.parametrize(
    "statement",
    [
        "Calculer 3+3.\n" + BLOCK,
        "Calculer 2+2.\n" + BLOCK,
        CANONICAL_INTRODUCTION + "\n" + BLOCK
        + "\nCalculer aussi 5+5.",
        BLOCK + "\n" + BLOCK,
        "Exercice sans instruction.",
        BLOCK,
        None,
        "x" * 20001
    ]
)
def test_restricted_statements(statement):

    assert not check_math_statement(statement).allowed


def test_original_statement_preserved():

    statement = CANONICAL_INTRODUCTION + "\n" + BLOCK

    original = statement

    check_math_statement(statement)

    assert statement == original
