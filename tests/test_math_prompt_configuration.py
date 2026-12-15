from pathlib import Path

import pytest

from tools.math_statement_guard import (
    CANONICAL_INTRODUCTION,
    check_math_statement
)

from tools.math_task_extractor import extract_math_task


PROMPTS = [
    "prompts/generator_qcm.txt",
    "prompts/generator_exercise.txt",
    "prompts/corrector.txt"
]

MARKER = "=== VERIFICATION MATHEMATIQUE STRUCTUREE ==="


@pytest.mark.parametrize("filename", PROMPTS)
def test_math_instruction_present(filename):
    text = Path(filename).read_text(encoding="utf-8")

    assert text.count(MARKER) == 1
    assert CANONICAL_INTRODUCTION in text


@pytest.mark.parametrize("filename", PROMPTS)
def test_multidomain_preserved(filename):
    text = Path(filename).read_text(encoding="utf-8")

    assert "multidomaine" in text.lower()
    assert "questions conceptuelles" in text
    assert "exercices Python" in text


@pytest.mark.parametrize("filename", PROMPTS)
def test_original_prompt_preserved(filename):
    path = Path(filename)

    backup = (
        Path("results/experiments/prompts_before_sympy")
        / path.name
    )

    original = backup.read_text(encoding="utf-8")
    updated = path.read_text(encoding="utf-8")

    assert updated.startswith(original.rstrip())


@pytest.mark.parametrize("filename", PROMPTS)
def test_math_example_compatible(filename):
    text = Path(filename).read_text(encoding="utf-8")

    example = (
        CANONICAL_INTRODUCTION
        + "\n"
        + "```math\n"
        + '{"operation":"calculate","expression":"2+3*4"}'
        + "\n```"
    )

    assert example in text
    assert check_math_statement(example).allowed

    result = extract_math_task(example)

    assert result.status == "found"
    assert result.task.operation == "calculate"
    assert result.task.expression == "2+3*4"
