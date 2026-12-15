import json

from database.connection import connect
from database.repository import decode_content
from tools.difficulty_calibrator import normalize


STATUSES = {
    "pending_review",
    "approved",
    "rejected",
    "needs_revision"
}

TRANSITIONS = {
    "pending_review": {
        "approved", "rejected", "needs_revision"
    },
    "needs_revision": {
        "approved", "rejected"
    },
    "approved": {
        "needs_revision", "rejected"
    },
    "rejected": {
        "pending_review"
    }
}

CONTENT_TYPES = {
    "qcm", "theorique", "pratique", "fiche_revision"
}

VARIANT_TYPES = {
    "option_shuffle", "numeric", "semantic"
}

DIFFICULTIES = {
    "Facile", "Intermédiaire", "Difficile"
}


class BankManagement:

    def __init__(self, bank):

        self.bank = bank
        self.db_path = bank.db_path

    def search_contents(
        self,
        query=None,
        content_type=None,
        difficulty=None,
        bloom_level=None,
        status=None
    ):

        filters = []
        parameters = []

        definitions = (
            ("content_type", content_type, CONTENT_TYPES),
            ("difficulty", difficulty, DIFFICULTIES),
            ("status", status, STATUSES),
            ("bloom_level", bloom_level, None)
        )

        for column, value, allowed in definitions:

            if value is None:
                continue

            if allowed is not None and value not in allowed:
                raise ValueError(f"Filtre invalide : {column}")

            filters.append(f"{column} = ?")
            parameters.append(value)

        sql = "SELECT * FROM contents"

        if filters:
            sql += " WHERE " + " AND ".join(filters)

        sql += " ORDER BY created_at, content_id"

        with connect(self.db_path) as connection:

            rows = connection.execute(
                sql, parameters
            ).fetchall()

        results = [
            decode_content(row)
            for row in rows
        ]

        if query is not None:

            keyword = normalize(query)

            results = [
                row for row in results
                if keyword in normalize(
                    row["concept"]
                    + " "
                    + json.dumps(
                        row["payload"]["content"],
                        ensure_ascii=False
                    )
                )
            ]

        return results

    def list_variants(
        self,
        original_id=None,
        variant_type=None,
        status=None
    ):

        filters = []
        parameters = []

        if variant_type is not None:

            if variant_type not in VARIANT_TYPES:
                raise ValueError("Type de variante invalide.")

            filters.append("variant_type = ?")
            parameters.append(variant_type)

        if original_id is not None:

            filters.append("original_id = ?")
            parameters.append(original_id)

        if status is not None:

            if status not in STATUSES:
                raise ValueError("Statut invalide.")

            filters.append("status = ?")
            parameters.append(status)

        sql = "SELECT * FROM variants"

        if filters:
            sql += " WHERE " + " AND ".join(filters)

        sql += " ORDER BY created_at, variant_id"

        with connect(self.db_path) as connection:

            rows = connection.execute(
                sql, parameters
            ).fetchall()

        results = []

        for row in rows:

            item = dict(row)

            item["payload"] = json.loads(
                item.pop("payload_json")
            )

            results.append(item)

        return results

    def review(
        self,
        identifier,
        new_status,
        reviewer,
        comment,
        target="content"
    ):

        if target not in {"content", "variant"}:
            raise ValueError("Cible invalide.")

        if new_status not in STATUSES:
            raise ValueError("Statut invalide.")

        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ValueError("Validateur obligatoire.")

        if not isinstance(comment, str) or not comment.strip():
            raise ValueError("Commentaire obligatoire.")

        table, key = (
            ("contents", "content_id")
            if target == "content"
            else ("variants", "variant_id")
        )

        with connect(self.db_path) as connection:

            connection.execute("BEGIN IMMEDIATE")

            current = connection.execute(
                f"SELECT * FROM {table} WHERE {key} = ?",
                (identifier,)
            ).fetchone()

            if current is None:
                raise KeyError(identifier)

            previous = current["status"]

            if new_status not in TRANSITIONS[previous]:
                raise ValueError("Transition de statut interdite.")

            if (
                target == "variant"
                and new_status == "approved"
                and current["original_id"] is not None
            ):

                parent = connection.execute(
                    """
                    SELECT status FROM contents
                    WHERE content_id = ?
                    """,
                    (current["original_id"],)
                ).fetchone()

                if parent is None or parent["status"] != "approved":
                    raise ValueError(
                        "Le contenu original doit etre approuve."
                    )

            if (
                target == "content"
                and previous == "approved"
                and new_status != "approved"
            ):

                approved_variants = connection.execute(
                    """
                    SELECT COUNT(*) FROM variants
                    WHERE original_id = ?
                    AND status = 'approved'
                    """,
                    (identifier,)
                ).fetchone()[0]

                if approved_variants:
                    raise ValueError(
                        "Reexaminer d'abord les variantes approuvees."
                    )

            if target == "content":

                connection.execute(
                    """
                    UPDATE contents
                    SET status = ?,
                    updated_at = CURRENT_TIMESTAMP
                    WHERE content_id = ?
                    """,
                    (new_status, identifier)
                )

            else:

                connection.execute(
                    """
                    UPDATE variants
                    SET status = ?
                    WHERE variant_id = ?
                    """,
                    (new_status, identifier)
                )

            cursor = connection.execute(
                """
                INSERT INTO review_history (
                    content_id,
                    variant_id,
                    previous_status,
                    new_status,
                    reviewer,
                    comment
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    identifier if target == "content" else None,
                    identifier if target == "variant" else None,
                    previous,
                    new_status,
                    reviewer.strip(),
                    comment.strip()
                )
            )

            review_id = cursor.lastrowid

        return {
            "review_id": review_id,
            "identifier": identifier,
            "target": target,
            "previous_status": previous,
            "new_status": new_status,
            "reviewer": reviewer.strip(),
            "comment": comment.strip()
        }

    def history(self, identifier, target="content"):

        if target not in {"content", "variant"}:
            raise ValueError("Cible invalide.")

        column = (
            "content_id"
            if target == "content"
            else "variant_id"
        )

        with connect(self.db_path) as connection:

            rows = connection.execute(
                f"""
                SELECT * FROM review_history
                WHERE {column} = ?
                ORDER BY review_id
                """,
                (identifier,)
            ).fetchall()

        return [dict(row) for row in rows]

    def dashboard(self):

        with connect(self.db_path) as connection:

            content_rows = connection.execute(
                """
                SELECT status, COUNT(*) AS total
                FROM contents
                GROUP BY status
                """
            ).fetchall()

            variant_rows = connection.execute(
                """
                SELECT status, COUNT(*) AS total
                FROM variants
                GROUP BY status
                """
            ).fetchall()

        contents = {
            status: 0 for status in sorted(STATUSES)
        }

        variants = {
            status: 0 for status in sorted(STATUSES)
        }

        for row in content_rows:
            contents[row["status"]] = row["total"]

        for row in variant_rows:
            variants[row["status"]] = row["total"]

        return {
            "contents": contents,
            "variants": variants,
            "total_items": (
                sum(contents.values())
                + sum(variants.values())
            ),
            "approved_items": (
                contents["approved"]
                + variants["approved"]
            )
        }
