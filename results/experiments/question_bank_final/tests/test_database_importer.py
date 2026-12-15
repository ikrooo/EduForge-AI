import json
import sqlite3

from pathlib import Path

import pytest

from database.connection import connect
from database.repository import QuestionBank

from database.importer import (
    load_original_contents,
    import_existing_results,
    import_variant,
    import_content
)


@pytest.fixture
def bank(tmp_path):

    return QuestionBank(
        tmp_path / "import_test.db"
    )


@pytest.fixture
def imported_bank(bank):

    import_existing_results(bank)

    return bank


def test_load_original_contents():

    items = load_original_contents("results")

    assert len(items) == 6


def test_import_contents(imported_bank):

    assert imported_bank.statistics()["contents"] == 6


def test_import_variants(imported_bank):

    assert imported_bank.statistics()["variants"] == 27


def test_import_difficulty_reports(imported_bank):

    assert (
        imported_bank.statistics()["difficulty_reports"]
        == 5
    )


def test_import_documents(imported_bank):

    assert imported_bank.statistics()["documents"] >= 1


def test_import_idempotence(imported_bank):

    before = imported_bank.statistics()

    result = import_existing_results(imported_bank)

    assert result["statistics"] == before

    assert all(
        value == 0
        for value in result["inserted"].values()
    )


def test_original_content_status(imported_bank):

    assert all(
        item["status"] == "pending_review"
        for item in imported_bank.list_contents()
    )


def test_variant_status(imported_bank):

    with connect(imported_bank.db_path) as connection:

        rows = connection.execute(
            "SELECT status FROM variants"
        ).fetchall()

    assert all(
        row["status"] == "pending_review"
        for row in rows
    )


@pytest.mark.parametrize(
    "variant_type,expected",
    [
        ("option_shuffle", 9),
        ("numeric", 15),
        ("semantic", 3)
    ]
)
def test_variant_distribution(
    imported_bank, variant_type, expected
):

    with connect(imported_bank.db_path) as connection:

        count = connection.execute(
            """
            SELECT COUNT(*)
            FROM variants
            WHERE variant_type = ?
            """,
            (variant_type,)
        ).fetchone()[0]

    assert count == expected


def test_rejected_variant_excluded(imported_bank):

    with connect(imported_bank.db_path) as connection:

        row = connection.execute(
            """
            SELECT variant_id
            FROM variants
            WHERE variant_id = ?
            """,
            ("SEM-V-caa2a3f8f5dfea84",)
        ).fetchone()

    assert row is None


def test_numeric_provenance(imported_bank):

    with connect(imported_bank.db_path) as connection:

        rows = connection.execute(
            """
            SELECT original_id, template_id
            FROM variants
            WHERE variant_type = 'numeric'
            """
        ).fetchall()

    assert all(
        row["original_id"] is None
        and row["template_id"] is not None
        for row in rows
    )


def test_referential_integrity(imported_bank):

    with connect(imported_bank.db_path) as connection:

        assert not connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()


def test_database_integrity(imported_bank):

    with connect(imported_bank.db_path) as connection:

        assert connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"


def test_orphan_variant_rejected(bank):

    report = json.loads(
        Path("results/qcm_variants_report.json")
        .read_text(encoding="utf-8")
    )

    row = report["variants"][0]

    with pytest.raises(sqlite3.IntegrityError):

        with connect(bank.db_path) as connection:

            import_variant(connection, row)


def test_review_required(bank):

    with pytest.raises(ValueError):

        with connect(bank.db_path) as connection:

            import_variant(connection, {
                "human_validation_required": False
            })


def test_existing_validation_preserved(imported_bank):

    item = imported_bank.list_contents()[0]

    with connect(imported_bank.db_path) as connection:

        connection.execute(
            """
            UPDATE contents
            SET status = 'approved'
            WHERE content_id = ?
            """,
            (item["content_id"],)
        )

    import_existing_results(imported_bank)

    assert imported_bank.get_content(
        item["content_id"]
    )["status"] == "approved"


def test_import_conflict_rejected(bank):

    original = load_original_contents("results")[0]

    with connect(bank.db_path) as connection:

        import_content(connection, original)

    modified = original.model_copy(
        update={"difficulty": "Difficile"}
    )

    with pytest.raises(ValueError):

        with connect(bank.db_path) as connection:

            import_content(connection, modified)


def test_persistence(imported_bank):

    restored = QuestionBank(imported_bank.db_path)

    assert restored.statistics()["contents"] == 6
    assert restored.statistics()["variants"] == 27
