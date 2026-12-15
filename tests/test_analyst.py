import pytest

from pydantic import ValidationError

from agents.schemas import (
    LearningObjective,
    PassageAnalysis,
    CourseAnalysis
)

from agents.analyst import (
    concept_in_evidence,
    validate_sources,
    analyze_course
)


CHUNK = {
    "chunk_id": "test_page_1_0",
    "source": "test.pdf",
    "source_type": "page",
    "source_number": 1,
    "text": (
        "Les variables en Python. "
        "Une variable permet de stocker une valeur."
    )
}


def make_objective(**changes):

    data = {
        "objective": "Expliquer le role d'une variable.",
        "concept": "variable",
        "bloom_level": "Comprendre",
        "source_id": CHUNK["chunk_id"],
        "evidence": (
            "Une variable permet de stocker une valeur."
        )
    }

    data.update(changes)

    return LearningObjective(**data)


def make_analysis(objective):

    return CourseAnalysis(
        title="Variables Python",
        concepts=[objective.concept],
        objectives=[objective],
        summary="Introduction aux variables."
    )


def test_valid_objective():

    objective = make_objective()

    assert objective.concept == "variable"


def test_invalid_bloom():

    with pytest.raises(ValidationError):
        make_objective(bloom_level="Inconnu")


def test_bloom_as_concept():

    with pytest.raises(ValidationError):
        make_objective(concept="Comprendre")


def test_identifier_as_concept():

    with pytest.raises(ValidationError):
        make_objective(
            concept="test_page_1_0"
        )


def test_json_as_concept():

    with pytest.raises(ValidationError):
        make_objective(
            concept='{"notion": "variable"}'
        )


def test_simple_concept():

    assert concept_in_evidence(
        "variable",
        CHUNK["text"]
    )


def test_plural_normalization():

    assert concept_in_evidence(
        "variables",
        "Une variable stocke une valeur."
    )


def test_accent_normalization():

    assert concept_in_evidence(
        "réseau",
        "Un reseau informatique."
    )


def test_composite_concept():

    assert concept_in_evidence(
        "if, else, elif",
        "if teste une condition. "
        "else est alternatif. "
        "elif teste une autre condition."
    )


def test_unknown_concept():

    assert not concept_in_evidence(
        "Blockchain",
        CHUNK["text"]
    )


def test_valid_source():

    analysis = make_analysis(
        make_objective()
    )

    validate_sources(
        analysis,
        [CHUNK]
    )


def test_unknown_source():

    analysis = make_analysis(
        make_objective(
            source_id="invalid_page_99_0"
        )
    )

    with pytest.raises(ValueError):
        validate_sources(
            analysis,
            [CHUNK]
        )


def test_fabricated_evidence():

    analysis = make_analysis(
        make_objective(
            evidence="Une variable chiffre les donnees."
        )
    )

    with pytest.raises(ValueError):
        validate_sources(
            analysis,
            [CHUNK]
        )


def test_unsupported_concept():

    analysis = make_analysis(
        make_objective(
            concept="Blockchain"
        )
    )

    with pytest.raises(ValueError):
        validate_sources(
            analysis,
            [CHUNK]
        )


def test_extra_json_field():

    with pytest.raises(ValidationError):

        PassageAnalysis(
            concept="variable",
            objective="Expliquer une variable.",
            bloom_level="Comprendre",
            evidence="Une variable stocke une valeur.",
            unexpected_field="invalid"
        )


def test_empty_course():

    with pytest.raises(ValueError):
        analyze_course([])


def test_invalid_batch_size():

    with pytest.raises(ValueError):
        analyze_course(
            [CHUNK],
            batch_size=0
        )
