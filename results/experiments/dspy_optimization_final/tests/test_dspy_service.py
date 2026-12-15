from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from optimization.service import PedagogicalQAService


@pytest.fixture
def service(monkeypatch):

    program = Mock(
        return_value=SimpleNamespace(answer="20")
    )

    monkeypatch.setattr(
        "optimization.service.build_program",
        lambda strategy: program
    )

    instance = PedagogicalQAService(
        optimized=False,
        lm=Mock()
    )

    return instance


def test_valid_answer(service):

    result = service.answer(
        "genie_electrique",
        "La loi d'Ohm est U=R*I.",
        "Calculer U pour R=10 et I=2."
    )

    assert result["answer"] == "20"
    assert result["status"] == "generated"
    assert result["optimized"] is False
    assert result["human_validation_required"] is True


@pytest.mark.parametrize(
    "domain",
    [
        "mathematiques",
        "python",
        "cybersecurite",
        "genie_electrique",
        "management"
    ]
)
def test_supported_domains(service, domain):

    result = service.answer(
        domain,
        "Passage pedagogique.",
        "Question pedagogique."
    )

    assert result["domain"] == domain


def test_invalid_domain(service):

    with pytest.raises(ValueError):
        service.answer(
            "inconnu",
            "Passage.",
            "Question."
        )


@pytest.mark.parametrize(
    "passage,question",
    [
        ("", "Question."),
        ("Passage.", ""),
        (" ", "Question."),
        ("Passage.", " "),
        ("x" * 12001, "Question."),
        ("Passage.", "x" * 2001)
    ]
)
def test_invalid_inputs(service, passage, question):

    with pytest.raises(ValueError):
        service.answer(
            "python",
            passage,
            question
        )


def test_non_text_input(service):

    with pytest.raises(TypeError):
        service.answer(
            "python",
            None,
            "Question."
        )


@pytest.mark.parametrize(
    "answer",
    [
        "",
        " ",
        None,
        123,
        "{answer}",
        "{{answer}}",
        "[answer]",
        "<answer>",
        "x" * 2001
    ]
)
def test_invalid_predictions(service, answer):

    service.program.return_value = SimpleNamespace(
        answer=answer
    )

    with pytest.raises(ValueError):
        service.answer(
            "python",
            "Passage.",
            "Question."
        )


def test_optimized_program_loading():

    instance = PedagogicalQAService(
        optimized=True,
        lm=Mock()
    )

    count = sum(
        len(predictor.demos)
        for _, predictor in
        instance.program.named_predictors()
    )

    assert instance.optimized is True
    assert count == 4
