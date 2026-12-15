import pytest

from database.repository import QuestionBank
from database.importer import import_existing_results
from database.management import BankManagement


@pytest.fixture
def manager(tmp_path):

    bank = QuestionBank(
        tmp_path / "management.db"
    )

    import_existing_results(bank)

    return BankManagement(bank)


@pytest.fixture
def content(manager):

    return manager.search_contents(
        content_type="qcm"
    )[0]


@pytest.fixture
def variant(manager, content):

    return manager.list_variants(
        original_id=content["content_id"]
    )[0]


def test_all_contents(manager):

    assert len(manager.search_contents()) == 6


@pytest.mark.parametrize(
    "content_type,expected",
    [
        ("qcm", 3),
        ("theorique", 1),
        ("pratique", 1),
        ("fiche_revision", 1)
    ]
)
def test_content_type_filter(manager, content_type, expected):

    assert len(
        manager.search_contents(
            content_type=content_type
        )
    ) == expected


def test_search(manager):

    results = manager.search_contents(
        query="variables"
    )

    assert results


def test_search_case_insensitive(manager):

    assert (
        manager.search_contents(query="VARIABLES")
        == manager.search_contents(query="variables")
    )


def test_unknown_search(manager):

    assert manager.search_contents(
        query="xyz_unavailable_987"
    ) == []


def test_difficulty_filter(manager):

    rows = manager.search_contents(
        difficulty="Facile"
    )

    assert rows

    assert all(
        row["difficulty"] == "Facile"
        for row in rows
    )


def test_bloom_filter(manager):

    rows = manager.search_contents(
        bloom_level="Appliquer"
    )

    assert rows

    assert all(
        row["bloom_level"] == "Appliquer"
        for row in rows
    )


def test_combined_filters(manager):

    rows = manager.search_contents(
        content_type="qcm",
        difficulty="Facile",
        status="pending_review"
    )

    assert len(rows) == 1


def test_invalid_filter(manager):

    with pytest.raises(ValueError):
        manager.search_contents(status="unknown")


def test_all_variants(manager):

    assert len(manager.list_variants()) == 27


@pytest.mark.parametrize(
    "variant_type,expected",
    [
        ("option_shuffle", 9),
        ("numeric", 15),
        ("semantic", 3)
    ]
)
def test_variant_filters(manager, variant_type, expected):

    assert len(
        manager.list_variants(
            variant_type=variant_type
        )
    ) == expected


def test_approval(manager, content):

    result = manager.review(
        content["content_id"],
        "approved",
        "Teacher-Test",
        "Validation simulee."
    )

    assert result["new_status"] == "approved"

    assert len(
        manager.search_contents(status="approved")
    ) == 1


def test_rejection(manager, content):

    manager.review(
        content["content_id"],
        "rejected",
        "Teacher-Test",
        "Correction necessaire."
    )

    assert len(
        manager.search_contents(status="rejected")
    ) == 1


def test_revision(manager, content):

    manager.review(
        content["content_id"],
        "needs_revision",
        "Teacher-Test",
        "Revoir la formulation."
    )

    assert len(
        manager.search_contents(
            status="needs_revision"
        )
    ) == 1


def test_review_history(manager, content):

    identifier = content["content_id"]

    manager.review(
        identifier,
        "needs_revision",
        "Teacher-Test",
        "Revision demandee."
    )

    manager.review(
        identifier,
        "approved",
        "Teacher-Test",
        "Revision acceptee."
    )

    history = manager.history(identifier)

    assert len(history) == 2
    assert history[0]["new_status"] == "needs_revision"
    assert history[1]["new_status"] == "approved"


def test_invalid_transition(manager, content):

    with pytest.raises(ValueError):

        manager.review(
            content["content_id"],
            "pending_review",
            "Teacher-Test",
            "Transition invalide."
        )


def test_missing_reviewer(manager, content):

    with pytest.raises(ValueError):

        manager.review(
            content["content_id"],
            "approved",
            "",
            "Validation."
        )


def test_missing_comment(manager, content):

    with pytest.raises(ValueError):

        manager.review(
            content["content_id"],
            "approved",
            "Teacher-Test",
            ""
        )


def test_unknown_identifier(manager):

    with pytest.raises(KeyError):

        manager.review(
            "UNKNOWN",
            "approved",
            "Teacher-Test",
            "Validation."
        )


def test_variant_requires_approved_parent(manager, variant):

    with pytest.raises(ValueError, match="original"):

        manager.review(
            variant["variant_id"],
            "approved",
            "Teacher-Test",
            "Validation.",
            target="variant"
        )


def test_variant_approval(manager, content, variant):

    manager.review(
        content["content_id"],
        "approved",
        "Teacher-Test",
        "Original valide."
    )

    manager.review(
        variant["variant_id"],
        "approved",
        "Teacher-Test",
        "Variante validee.",
        target="variant"
    )

    assert len(
        manager.list_variants(status="approved")
    ) == 1

    assert len(
        manager.history(
            variant["variant_id"],
            target="variant"
        )
    ) == 1


def test_parent_status_protected(manager, content, variant):

    manager.review(
        content["content_id"],
        "approved",
        "Teacher-Test",
        "Original valide."
    )

    manager.review(
        variant["variant_id"],
        "approved",
        "Teacher-Test",
        "Variante validee.",
        target="variant"
    )

    with pytest.raises(ValueError, match="variantes"):

        manager.review(
            content["content_id"],
            "rejected",
            "Teacher-Test",
            "Rejet."
        )


def test_numeric_variant_approval(manager):

    variant = manager.list_variants(
        variant_type="numeric"
    )[0]

    manager.review(
        variant["variant_id"],
        "approved",
        "Teacher-Test",
        "Calcul controle.",
        target="variant"
    )

    assert len(
        manager.list_variants(status="approved")
    ) == 1


def test_initial_dashboard(manager):

    dashboard = manager.dashboard()

    assert dashboard["total_items"] == 33
    assert dashboard["approved_items"] == 0
    assert dashboard["contents"]["pending_review"] == 6
    assert dashboard["variants"]["pending_review"] == 27


def test_dashboard_after_review(manager, content):

    manager.review(
        content["content_id"],
        "approved",
        "Teacher-Test",
        "Validation simulee."
    )

    assert manager.dashboard()["approved_items"] == 1


def test_sql_injection_search(manager):

    assert manager.search_contents(
        query="' OR 1=1 --"
    ) == []
