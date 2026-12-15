import json
from types import SimpleNamespace
from unittest.mock import Mock

from optimization.evaluator import (
    evaluate_program,
    summarize_results
)


def reference_rows():

    return [
        {
            "id": "TEST-01",
            "domain": "management",
            "passage": "Le cycle PDCA commence par Plan.",
            "question": "Quelle est la premiere phase ?",
            "answer": "Plan"
        },
        {
            "id": "TEST-02",
            "domain": "cybersecurite",
            "passage": "Un pare-feu filtre le trafic.",
            "question": "Quel dispositif filtre le trafic ?",
            "answer": "pare-feu"
        }
    ]


def test_correct_predictions(monkeypatch):

    monkeypatch.setattr(
        "optimization.evaluator.load_split",
        lambda name: reference_rows()
    )

    program = Mock(
        side_effect=[
            SimpleNamespace(answer="Plan"),
            SimpleNamespace(answer="Pare-feu")
        ]
    )

    report = evaluate_program(program, "direct")

    assert report["summary"]["accuracy_percent"] == 100.0
    assert report["summary"]["correct"] == 2
    assert report["complete"] is True


def test_incorrect_prediction(monkeypatch):

    monkeypatch.setattr(
        "optimization.evaluator.load_split",
        lambda name: reference_rows()
    )

    program = Mock(
        side_effect=[
            SimpleNamespace(answer="Do"),
            SimpleNamespace(answer="Pare-feu")
        ]
    )

    report = evaluate_program(program, "direct")

    assert report["summary"]["accuracy_percent"] == 50.0
    assert report["summary"]["incorrect"] == 1


def test_model_error(monkeypatch):

    monkeypatch.setattr(
        "optimization.evaluator.load_split",
        lambda name: reference_rows()
    )

    program = Mock(
        side_effect=[
            RuntimeError("Erreur simulee"),
            SimpleNamespace(answer="Pare-feu")
        ]
    )

    report = evaluate_program(program, "direct")

    assert report["summary"]["errors"] == 1
    assert report["summary"]["correct"] == 1
    assert report["complete"] is True


def test_empty_prediction(monkeypatch):

    monkeypatch.setattr(
        "optimization.evaluator.load_split",
        lambda name: reference_rows()
    )

    program = Mock(
        return_value=SimpleNamespace(answer="")
    )

    report = evaluate_program(program, "direct")

    assert report["summary"]["correct"] == 0
    assert report["summary"]["errors"] == 2


def test_report_saved(monkeypatch, tmp_path):

    monkeypatch.setattr(
        "optimization.evaluator.load_split",
        lambda name: reference_rows()
    )

    program = Mock(
        side_effect=[
            SimpleNamespace(answer="Plan"),
            SimpleNamespace(answer="Pare-feu")
        ]
    )

    destination = tmp_path / "report.json"

    report = evaluate_program(
        program,
        "direct",
        output_path=destination
    )

    saved = json.loads(
        destination.read_text(encoding="utf-8")
    )

    assert saved == report


def test_no_answer_leakage(monkeypatch):

    monkeypatch.setattr(
        "optimization.evaluator.load_split",
        lambda name: reference_rows()
    )

    program = Mock(
        return_value=SimpleNamespace(answer="Plan")
    )

    evaluate_program(program, "direct")

    for call in program.call_args_list:

        assert set(call.kwargs) == {
            "domain",
            "passage",
            "question"
        }

        assert "answer" not in call.kwargs


def test_empty_summary():

    summary = summarize_results([])

    assert summary["total"] == 0
    assert summary["accuracy_percent"] == 0.0
    assert summary["errors"] == 0


def test_domain_summary(monkeypatch):

    monkeypatch.setattr(
        "optimization.evaluator.load_split",
        lambda name: reference_rows()
    )

    program = Mock(
        side_effect=[
            SimpleNamespace(answer="Plan"),
            SimpleNamespace(answer="IDS")
        ]
    )

    report = evaluate_program(program, "direct")

    domains = report["summary"]["by_domain"]

    assert domains["management"]["accuracy_percent"] == 100.0
    assert domains["cybersecurite"]["accuracy_percent"] == 0.0
