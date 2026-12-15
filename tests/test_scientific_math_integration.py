import json
from pathlib import Path

import pytest

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary
)

from tools.scientific_verifier import verify_content

from tests.test_math_verification_isolation import (
    make_qcm,
    make_exercise
)


def test_automatic_math_qcm():

    item = make_qcm()

    report = verify_content(item)

    assert report.method == "sympy"
    assert report.status == "verified"
    assert report.computed_answer == "14"


def test_automatic_math_exercise():

    item = make_exercise()

    report = verify_content(item)

    assert report.method == "sympy"
    assert report.status == "verified"
    assert report.computed_answer == "3*x**2"


def test_incorrect_math_qcm():

    report = verify_content(
        make_qcm(correct="A")
    )

    assert report.method == "sympy"
    assert report.status == "incorrect"


def test_ambiguous_math_qcm():

    item = make_qcm(
        expression="1/3+1/6",
        options=["1/3", "1/2", "0.5", "2/3"]
    )

    report = verify_content(item)

    assert report.status == "ambiguous"
    assert report.matching_options == ["B", "C"]


def test_incorrect_math_exercise():

    report = verify_content(
        make_exercise(answer="2*x")
    )

    assert report.method == "sympy"
    assert report.status == "incorrect"


def test_restricted_math_domain():

    report = verify_content(
        make_qcm(expression="x/x")
    )

    assert report.method == "sympy"
    assert report.status == "not_verifiable"


def test_invalid_math_block():

    data = make_qcm().model_dump()

    data["content"]["question"] = (
        "Traiter l'instruction mathematique suivante.\n"
        "```math\n"
        "JSON invalide\n"
        "```"
    )

    item = GeneratedQCM.model_validate(data)

    report = verify_content(item)

    assert report.method == "sympy"
    assert report.status == "not_verifiable"


def test_conflicting_statement():

    data = make_qcm().model_dump()

    data["content"]["question"] = (
        "Calculer la valeur de 3+3.\n"
        "```math\n"
        '{"operation":"calculate","expression":"2+2"}'
        "\n```"
    )

    item = GeneratedQCM.model_validate(data)

    report = verify_content(item)

    assert report.method == "sympy"
    assert report.status == "requires_human_review"


def test_python_qcm_compatibility():

    data = make_qcm().model_dump()

    data["content"].update({
        "question": (
            "Quelle est la sortie de ce programme ?\n"
            "```python\n"
            "print(2+3*4)\n"
            "```"
        ),
        "option_a": "10",
        "option_b": "14",
        "option_c": "20",
        "option_d": "30",
        "correct_answer": "B"
    })

    item = GeneratedQCM.model_validate(data)

    report = verify_content(item)

    assert report.method == "python"
    assert report.status == "verified"
    assert report.computed_answer == "14"


def test_python_exercise_compatibility():

    data = json.loads(
        Path("results/generated_exercises.json")
        .read_text(encoding="utf-8")
    )

    reference = next(
        item
        for item in data
        if item["question_type"] == "pratique"
    )

    item = GeneratedExercise.model_validate(reference)

    report = verify_content(item)

    assert report.method == "python"
    assert report.status == "verified"


def test_theoretical_qcm():

    data = make_qcm().model_dump()

    data["content"].update({
        "question": "Quel est le role principal d'un pare-feu ?",
        "option_a": "Stocker les fichiers",
        "option_b": "Filtrer le trafic reseau",
        "option_c": "Compiler les applications",
        "option_d": "Augmenter la memoire",
        "correct_answer": "B",
        "explanation": "Un pare-feu controle le trafic reseau."
    })

    item = GeneratedQCM.model_validate(data)

    report = verify_content(item)

    assert report.method == "none"
    assert report.status == "not_applicable"


def test_theoretical_exercise():

    data = make_exercise().model_dump()

    data["content"].update({
        "statement": (
            "Expliquer le principe de la segmentation reseau."
        ),
        "expected_answer": (
            "Diviser un reseau en segments distincts."
        ),
        "explanation": (
            "La segmentation facilite le controle des communications."
        )
    })

    item = GeneratedExercise.model_validate(data)

    report = verify_content(item)

    assert report.method == "none"
    assert report.status == "not_applicable"


def test_summary_compatibility():

    data = json.loads(
        Path("results/generated_summary.json")
        .read_text(encoding="utf-8")
    )

    item = GeneratedSummary.model_validate(data)

    report = verify_content(item)

    assert report.method == "none"
    assert report.status == "not_applicable"


def test_human_validation_required():

    report = verify_content(make_qcm())

    assert report.human_validation_required is True


def test_original_content_preserved():

    item = make_qcm()

    before = item.model_dump()

    verify_content(item)

    assert item.model_dump() == before


def test_unsupported_content():

    with pytest.raises(TypeError):

        verify_content({})
