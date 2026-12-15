import json
import sqlite3

from pathlib import Path

import pytest

from agents.generation_schemas import GeneratedQCM

from database.connection import (
    connect,
    initialize_database
)

from database.repository import QuestionBank


@pytest.fixture
def bank(tmp_path):

    return QuestionBank(
        tmp_path / "test_eduforge.db"
    )


@pytest.fixture
def qcm():

    rows = json.loads(
        Path("results/generated_questions.json")
        .read_text(encoding="utf-8")
    )

    return GeneratedQCM.model_validate(rows[0])


def test_database_creation(tmp_path):

    path = initialize_database(
        tmp_path / "test.db"
    )

    assert path.is_file()


def test_six_tables(bank):

    assert set(bank.statistics()) == {
        "documents",
        "contents",
        "variants",
        "verification_reports",
        "difficulty_reports",
        "review_history"
    }


def test_empty_database(bank):

    assert all(
        value == 0
        for value in bank.statistics().values()
    )


def test_idempotent_initialization(bank):

    initialize_database(bank.db_path)

    assert bank.statistics()["contents"] == 0


def test_foreign_keys_enabled(bank):

    with connect(bank.db_path) as connection:

        result = connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]

        assert result == 1


def test_add_document(bank):

    bank.add_document(
        "DOC-01",
        "cours.pdf",
        "pdf"
    )

    assert bank.statistics()["documents"] == 1


def test_invalid_document_format(bank):

    with pytest.raises(sqlite3.IntegrityError):

        bank.add_document(
            "DOC-01",
            "cours.exe",
            "exe"
        )


def test_create_content(bank, qcm):

    identifier = bank.add_content(qcm)

    assert identifier == qcm.question_id
    assert bank.statistics()["contents"] == 1


def test_read_content(bank, qcm):

    bank.add_content(qcm)

    result = bank.get_content(qcm.question_id)

    assert result["concept"] == qcm.concept

    assert (
        result["payload"]["content"]["question"]
        == qcm.content.question
    )


def test_initial_status(bank, qcm):

    bank.add_content(qcm)

    result = bank.get_content(qcm.question_id)

    assert result["status"] == "pending_review"


def test_unknown_content(bank):

    assert bank.get_content("UNKNOWN") is None


def test_list_contents(bank, qcm):

    bank.add_content(qcm)

    assert len(bank.list_contents()) == 1


def test_duplicate_identifier(bank, qcm):

    bank.add_content(qcm)

    with pytest.raises(sqlite3.IntegrityError):

        bank.add_content(qcm)


def test_duplicate_fingerprint(bank, qcm):

    bank.add_content(qcm)

    duplicate = qcm.model_copy(
        update={"question_id": "QCM-DUPLICATE"}
    )

    with pytest.raises(sqlite3.IntegrityError):

        bank.add_content(duplicate)


def test_document_relationship(bank, qcm):

    bank.add_document(
        "DOC-01", "cours.pdf", "pdf"
    )

    bank.add_content(
        qcm, document_id="DOC-01"
    )

    result = bank.get_content(qcm.question_id)

    assert result["document_id"] == "DOC-01"


def test_missing_document_rejected(bank, qcm):

    with pytest.raises(sqlite3.IntegrityError):

        bank.add_content(
            qcm, document_id="UNKNOWN"
        )


def test_update_content(bank, qcm):

    bank.add_content(qcm)

    modified = qcm.model_copy(
        update={"difficulty": "Difficile"}
    )

    result = bank.update_content(
        qcm.question_id, modified
    )

    assert result["difficulty"] == "Difficile"


def test_update_wrong_identifier(bank, qcm):

    bank.add_content(qcm)

    with pytest.raises(ValueError):

        bank.update_content("UNKNOWN", qcm)


def test_update_missing_content(bank, qcm):

    with pytest.raises(KeyError):

        bank.update_content(qcm.question_id, qcm)


def test_delete_content(bank, qcm):

    bank.add_content(qcm)

    assert bank.delete_content(qcm.question_id)

    assert bank.get_content(qcm.question_id) is None


def test_delete_missing_content(bank):

    assert bank.delete_content("UNKNOWN") is False


def test_sql_injection_protection(bank, qcm):

    bank.add_content(qcm)

    assert bank.get_content(
        "' OR 1=1 --"
    ) is None

    assert bank.statistics()["contents"] == 1


def test_persistence(bank, qcm):

    bank.add_content(qcm)

    restored = QuestionBank(bank.db_path)

    assert restored.get_content(
        qcm.question_id
    ) is not None


def test_unsupported_content(bank):

    with pytest.raises(TypeError):

        bank.add_content(None)


def test_transaction_rollback(bank):

    with pytest.raises(RuntimeError):

        with connect(bank.db_path) as connection:

            connection.execute(
                """
                INSERT INTO documents (
                    document_id, filename, format
                )
                VALUES (?, ?, ?)
                """,
                ("DOC-01", "cours.pdf", "pdf")
            )

            raise RuntimeError("Erreur simulee.")

    assert bank.statistics()["documents"] == 0
