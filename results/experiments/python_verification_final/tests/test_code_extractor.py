import json

from pathlib import Path

import pytest

from tools.code_extractor import (
    extract_code,
    extract_content_code
)

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary
)


RESULTS = Path("results")


def load_json(filename):

    return json.loads(
        (RESULTS / filename).read_text(
            encoding="utf-8"
        )
    )


@pytest.mark.parametrize(
    "text,expected",
    [
        ("print(30)", "print(30)"),

        (
            "```python\nprint(30)\n```",
            "print(30)"
        ),

        (
            "Exemple :\n```python\nprint(30)\n```",
            "print(30)"
        ),

        (
            "```py\nprint(30)\n```",
            "print(30)"
        ),

        (
            "```PYTHON\nprint(30)\n```",
            "print(30)"
        )
    ]
)
def test_code_extraction(text, expected):

    result = extract_code(
        text,
        source_field="solution_code",
        allow_raw=True
    )

    assert result.status == "found"
    assert result.code == expected


@pytest.mark.parametrize(
    "text",
    ["", " ", "\n"]
)
def test_empty_code(text):

    result = extract_code(
        text,
        source_field="solution_code"
    )

    assert result.status == "missing"
    assert result.code is None


def test_missing_program():

    result = extract_code(
        "Quel est le resultat du programme suivant ?",
        source_field="question"
    )

    assert result.status == "missing"


def test_multiple_blocks():

    text = (
        "```python\nprint(1)\n```\n"
        "```python\nprint(2)\n```"
    )

    result = extract_code(
        text,
        source_field="question"
    )

    assert result.status == "multiple_blocks"
    assert len(result.blocks) == 2
    assert result.code is None


def test_unsupported_language():

    result = extract_code(
        "```javascript\nconsole.log(30)\n```",
        source_field="example"
    )

    assert result.status == "unsupported"


def test_incomplete_markdown():

    result = extract_code(
        "```python\nprint(30)",
        source_field="question"
    )

    assert result.status == "unsupported"


def test_indentation_preserved():

    text = (
        "```python\n"
        "if True:\n"
        "    print(30)\n"
        "```"
    )

    result = extract_code(
        text,
        source_field="question"
    )

    assert result.code == (
        "if True:\n    print(30)"
    )


def test_no_raw_code_from_question():

    result = extract_code(
        "print(30)",
        source_field="question",
        allow_raw=False
    )

    assert result.status == "missing"


def test_real_practical_exercise():

    exercises = load_json(
        "generated_exercises.json"
    )

    item = GeneratedExercise.model_validate(
        next(
            e for e in exercises
            if e["question_type"] == "pratique"
        )
    )

    result = extract_content_code(item)

    assert result.status == "found"

    assert result.source_field == "solution_code"

    assert result.code == (
        item.content.solution_code.strip()
    )


def test_real_incomplete_qcm():

    questions = load_json(
        "generated_questions.json"
    )

    item = GeneratedQCM.model_validate(
        questions[1]
    )

    result = extract_content_code(item)

    assert result.status == "missing"


def test_real_corrected_qcm():

    data = load_json(
        "reflection_qcm2.json"
    )

    item = GeneratedQCM.model_validate(
        data["final_content"]
    )

    result = extract_content_code(item)

    assert result.status == "found"

    assert result.source_field == "question"

    assert "if note >= 16:" in result.code

    # Ne pas inventer une initialisation absente.
    assert "note = 14" not in result.code


def test_summary_with_python_block():

    summary = GeneratedSummary.model_validate(
        load_json("generated_summary.json")
    )

    summary = summary.model_copy(
        update={
            "content": summary.content.model_copy(
                update={
                    "example": (
                        "```python\n"
                        "print(30)\n"
                        "```"
                    )
                }
            )
        }
    )

    result = extract_content_code(summary)

    assert result.status == "found"
    assert result.source_field == "example"
    assert result.code == "print(30)"


def test_unsupported_content():

    result = extract_content_code({})

    assert result.status == "unsupported"
