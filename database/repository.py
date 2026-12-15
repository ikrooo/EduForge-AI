import hashlib
import json

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary
)

from database.connection import (
    connect,
    initialize_database
)


def encode_json(value):

    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        allow_nan=False
    )


def fingerprint_payload(payload):

    encoded = encode_json(payload)

    return hashlib.sha256(
        encoded.encode("utf-8")
    ).hexdigest()


def prepare_content(item):

    if isinstance(item, GeneratedSummary):

        content_id = item.summary_id
        content_type = "fiche_revision"
        difficulty = None

    elif isinstance(
        item, (GeneratedQCM, GeneratedExercise)
    ):

        content_id = item.question_id
        content_type = item.question_type
        difficulty = item.difficulty

    else:

        raise TypeError(
            "Type de contenu non pris en charge."
        )

    payload = item.model_dump(mode="json")

    payload["status"] = "pending_review"

    fingerprint_data = {
        key: value
        for key, value in payload.items()
        if key not in {
            "question_id",
            "summary_id",
            "status"
        }
    }

    return {
        "content_id": content_id,
        "content_type": content_type,
        "concept": item.concept,
        "bloom_level": item.bloom_level,
        "difficulty": difficulty,
        "source_id": item.source_id,
        "payload_json": encode_json(payload),
        "fingerprint": fingerprint_payload(
            fingerprint_data
        )
    }


def decode_content(row):

    if row is None:
        return None

    result = dict(row)

    result["payload"] = json.loads(
        result.pop("payload_json")
    )

    return result


class QuestionBank:

    def __init__(self, db_path=None):

        self.db_path = initialize_database(db_path)

    def add_document(
        self,
        document_id,
        filename,
        format,
        metadata=None
    ):

        for value in (document_id, filename, format):

            if not isinstance(value, str) or not value.strip():
                raise ValueError("Document invalide.")

        with connect(self.db_path) as connection:

            connection.execute(
                """
                INSERT INTO documents (
                    document_id,
                    filename,
                    format,
                    metadata_json
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    document_id,
                    filename,
                    format.lower(),
                    encode_json(
                        metadata if metadata is not None
                        else {}
                    )
                )
            )

        return document_id

    def add_content(self, item, document_id=None):

        data = prepare_content(item)

        with connect(self.db_path) as connection:

            connection.execute(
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

        return data["content_id"]

    def get_content(self, content_id):

        with connect(self.db_path) as connection:

            row = connection.execute(
                """
                SELECT * FROM contents
                WHERE content_id = ?
                """,
                (content_id,)
            ).fetchone()

        return decode_content(row)

    def list_contents(self):

        with connect(self.db_path) as connection:

            rows = connection.execute(
                """
                SELECT * FROM contents
                ORDER BY created_at, content_id
                """
            ).fetchall()

        return [
            decode_content(row)
            for row in rows
        ]

    def update_content(self, content_id, item):

        data = prepare_content(item)

        if data["content_id"] != content_id:
            raise ValueError("Identifiant incompatible.")

        with connect(self.db_path) as connection:

            connection.execute("BEGIN IMMEDIATE")

            current = connection.execute(
                """
                SELECT status, content_type
                FROM contents
                WHERE content_id = ?
                """,
                (content_id,)
            ).fetchone()

            if current is None:
                raise KeyError(content_id)

            if current["status"] not in {
                "pending_review", "needs_revision"
            }:
                raise ValueError(
                    "Modification interdite pour ce statut."
                )

            if current["content_type"] != data["content_type"]:
                raise ValueError(
                    "Modification du type interdite."
                )

            variants = connection.execute(
                """
                SELECT COUNT(*) FROM variants
                WHERE original_id = ?
                """,
                (content_id,)
            ).fetchone()[0]

            if variants:
                raise ValueError(
                    "Contenu possedant des variantes."
                )

            connection.execute(
                """
                UPDATE contents
                SET concept = ?,
                    bloom_level = ?,
                    difficulty = ?,
                    source_id = ?,
                    payload_json = ?,
                    fingerprint = ?,
                    status = 'pending_review',
                    updated_at = CURRENT_TIMESTAMP
                WHERE content_id = ?
                """,
                (
                    data["concept"],
                    data["bloom_level"],
                    data["difficulty"],
                    data["source_id"],
                    data["payload_json"],
                    data["fingerprint"],
                    content_id
                )
            )

            for table in (
                "verification_reports",
                "difficulty_reports"
            ):

                connection.execute(
                    f"DELETE FROM {table} WHERE content_id = ?",
                    (content_id,)
                )

        return self.get_content(content_id)

    def delete_content(self, content_id):

        with connect(self.db_path) as connection:

            cursor = connection.execute(
                """
                DELETE FROM contents
                WHERE content_id = ?
                AND status = 'pending_review'
                """,
                (content_id,)
            )

            return cursor.rowcount == 1

    def statistics(self):

        tables = (
            "documents",
            "contents",
            "variants",
            "verification_reports",
            "difficulty_reports",
            "review_history"
        )

        with connect(self.db_path) as connection:

            return {
                table: connection.execute(
                    f"SELECT COUNT(*) FROM {table}"
                ).fetchone()[0]
                for table in tables
            }
