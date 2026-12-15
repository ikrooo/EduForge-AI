from unittest.mock import Mock

import dspy
import pytest

from optimization.signatures import PedagogicalQA

from optimization.programs import (
    DirectQA,
    ReasoningQA,
    build_program
)

from optimization.examples import (
    to_dspy_example,
    load_dspy_examples
)


@pytest.fixture
def reference():

    return {
        "id": "REFERENCE-01",
        "domain": "mathematiques",
        "passage": "Une addition permet de calculer une somme.",
        "question": "Calculer 2+3.",
        "answer": "5"
    }


def test_signature_inputs():

    assert set(PedagogicalQA.input_fields) == {
        "domain",
        "passage",
        "question"
    }


def test_signature_outputs():

    assert set(PedagogicalQA.output_fields) == {
        "answer"
    }


def test_direct_program():

    program = build_program("direct")

    assert isinstance(program, DirectQA)
    assert isinstance(program, dspy.Module)


def test_reasoning_program():

    program = build_program("reasoning")

    assert isinstance(program, ReasoningQA)
    assert isinstance(program, dspy.Module)


def test_invalid_strategy():

    with pytest.raises(ValueError):
        build_program("unknown")


def test_example_conversion(reference):

    example = to_dspy_example(reference)

    assert example.domain == reference["domain"]
    assert example.passage == reference["passage"]
    assert example.question == reference["question"]
    assert example.answer == reference["answer"]


def test_answer_not_in_inputs(reference):

    example = to_dspy_example(reference)

    inputs = dict(example.inputs().items())

    assert set(inputs) == {
        "domain",
        "passage",
        "question"
    }

    assert "answer" not in inputs


def test_answer_in_labels(reference):

    example = to_dspy_example(reference)

    labels = dict(example.labels().items())

    assert labels == {"answer": "5"}


@pytest.mark.parametrize(
    "split,size",
    [
        ("train", 30),
        ("validation", 10),
        ("test", 10)
    ]
)
def test_dataset_conversion(split, size):

    examples = load_dspy_examples(split)

    assert len(examples) == size

    assert all(
        isinstance(example, dspy.Example)
        for example in examples
    )


@pytest.mark.parametrize(
    "strategy",
    ["direct", "reasoning"]
)
def test_forward_without_llm(
    strategy, reference, monkeypatch
):

    program = build_program(strategy)

    predictor = Mock(
        return_value=dspy.Prediction(answer="5")
    )

    monkeypatch.setattr(
        program, "predictor", predictor
    )

    result = program.forward(
        domain=reference["domain"],
        passage=reference["passage"],
        question=reference["question"]
    )

    assert result.answer == "5"

    predictor.assert_called_once_with(
        domain=reference["domain"],
        passage=reference["passage"],
        question=reference["question"]
    )


def test_missing_field(reference):

    reference.pop("answer")

    with pytest.raises(ValueError):
        to_dspy_example(reference)


def test_empty_field(reference):

    reference["question"] = ""

    with pytest.raises(ValueError):
        to_dspy_example(reference)


def test_invalid_example():

    with pytest.raises(ValueError):
        to_dspy_example(None)


def test_original_example_preserved(reference):

    before = reference.copy()

    to_dspy_example(reference)

    assert reference == before
