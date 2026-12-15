import hashlib
import json

from pathlib import Path

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary
)

from database.connection import (
    PROJECT_ROOT,
    connect
)

from database.repository import (
    QuestionBank,
    prepare_content,
    encode_json
)


def load_json(path):

    return json.loads(
        Path(path).read_text(encoding="utf-8")
    )


def load_original_contents(results_dir):

    root = Path(results_dir)

    questions = load_json(
        root / "generated_questions.json"
    )

    exercises = load_json(
        root / "generated_exercises.json"
    )

    summary = load_json(
        root / "generated_summary.json"
    )

    return (
        [
            GeneratedQCM.model_validate(row)
            for row in questions
        ]
        + [
            GeneratedExercise.model_validate(row)
            for row in exercises
        ]
        + [
            GeneratedSummary.model_validate(summary)
        ]
    )


def import_document(connection, item):

    filename = item.source_file

    extension = Path(filename).suffix.lower().lstrip(".")

    if extension not in {"pdf", "pptx"}:
        raise ValueError("Format de document non pris en charge.")

    document_id = "DOC-" + hashlib.sha256(
        filename.encode("utf-8")
    ).hexdigest()[:16]

    connection.execute(
        """
        INSERT INTO documents (
            document_id,
            filename,
            format,
            metadata_json
        )
        VALUES (?, ?, ?, ?)
        ON CONFLICT(document_id) DO NOTHING
        """,
        (
            document_id,
            filename,
            extension,
            encode_json({
                "origin": "existing_generation",
                "identity_basis": "source_filename"
            })
        )
    )

    return document_id


def import_content(connection, item):

    document_id = import_document(
        connection, item
    )

    data = prepare_content(item)

    cursor = connection.execute(
        """
        INSERT INTO contents (
            content_id,
            document_id,
            content_type,
            concept,
            bloom_level,
            difficulty,
            source_id,
            payload_json,
            fingerprint,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(content_id) DO NOTHING
        """,
        (
            data["content_id"],
            document_id,
            data["content_type"],
            data["concept"],
            data["bloom_level"],
            data["difficulty"],
            data["source_id"],
            data["payload_json"],
            data["fingerprint"],
            "pending_review"
        )
    )

    existing = connection.execute(
        """
        SELECT fingerprint
        FROM contents
        WHERE content_id = ?
        """,
        (data["content_id"],)
    ).fetchone()

    if existing["fingerprint"] != data["fingerprint"]:
        raise ValueError(
            "Conflit avec un contenu existant : "
            + data["content_id"]
        )

    return cursor.rowcount


def import_variant(connection, row):

    if row.get("human_validation_required") is not True:
        raise ValueError("Validation humaine obligatoire.")

    variant_type = row["variant_type"]

    original_id = row.get("original_id")
    template_id = row.get("template_id")

    payload = encode_json(row)

    cursor = connection.execute(
        """
        INSERT INTO variants (
            variant_id,
            original_id,
            template_id,
            variant_type,
            payload_json,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(variant_id) DO NOTHING
        """,
        (
            row["variant_id"],
            original_id,
            template_id,
            variant_type,
            payload,
            "pending_review"
        )
    )

    existing = connection.execute(
        """
        SELECT payload_json
        FROM variants
        WHERE variant_id = ?
        """,
        (row["variant_id"],)
    ).fetchone()

    if existing["payload_json"] != payload:
        raise ValueError(
            "Conflit de variante : "
            + row["variant_id"]
        )

    return cursor.rowcount


def import_difficulty_report(connection, row):

    payload = encode_json(row)

    existing = connection.execute(
        """
        SELECT report_id
        FROM difficulty_reports
        WHERE content_id = ?
        AND payload_json = ?
        """,
        (row["content_id"], payload)
    ).fetchone()

    if existing is not None:
        return 0

    connection.execute(
        """
        INSERT INTO difficulty_reports (
            content_id,
            score,
            estimated_difficulty,
            aligned,
            payload_json
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            row["content_id"],
            row["score"],
            row["estimated_difficulty"],
            int(row["aligned"]),
            payload
        )
    )

    return 1


def import_existing_results(
    bank,
    results_dir=None
):

    root = Path(
        results_dir
        if results_dir is not None
        else PROJECT_ROOT / "results"
    )

    originals = load_original_contents(root)

    variant_files = (
        "qcm_variants_report.json",
        "numeric_variants_report.json",
        "semantic_variants_audited.json"
    )

    variants = []

    for filename in variant_files:

        report = load_json(root / filename)

        variants.extend(report["variants"])

    difficulty_reports = load_json(
        root / "difficulty_real_reports.json"
    )

    inserted = {
        "contents": 0,
        "variants": 0,
        "difficulty_reports": 0
    }

    with connect(bank.db_path) as connection:

        connection.execute("BEGIN IMMEDIATE")

        for item in originals:

            inserted["contents"] += import_content(
                connection, item
            )

        for row in variants:

            inserted["variants"] += import_variant(
                connection, row
            )

        for row in difficulty_reports:

            inserted["difficulty_reports"] += (
                import_difficulty_report(
                    connection, row
                )
            )

    return {
        "inserted": inserted,
        "statistics": bank.statistics()
    }
