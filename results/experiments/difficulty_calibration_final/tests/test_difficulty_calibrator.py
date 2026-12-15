import pytest

from tools.difficulty_calibrator import (
    WEIGHTS,
    DifficultyFactors,
    bloom_score,
    classify_difficulty,
    calibrate_difficulty
)


def test_weights():
    assert sum(WEIGHTS.values()) == pytest.approx(1.0)


@pytest.mark.parametrize(
    "level,expected",
    [
        ("Mémoriser", 10),
        ("Comprendre", 25),
        ("Appliquer", 50),
        ("Analyser", 70),
        ("Évaluer", 85),
        ("Créer", 100)
    ]
)
def test_bloom_scores(level, expected):
    assert bloom_score(level) == expected


@pytest.mark.parametrize(
    "score,expected",
    [
        (0, "Facile"),
        (34.99, "Facile"),
        (35, "Intermédiaire"),
        (49, "Intermédiaire"),
        (69.99, "Intermédiaire"),
        (70, "Difficile"),
        (100, "Difficile")
    ]
)
def test_thresholds(score, expected):
    assert classify_difficulty(score) == expected


@pytest.mark.parametrize(
    "value",
    [-1, 101, float("nan"), float("inf")]
)
def test_invalid_numeric_scores(value):
    with pytest.raises(ValueError):
        classify_difficulty(value)


@pytest.mark.parametrize("value", [True, "50", None])
def test_invalid_score_types(value):
    with pytest.raises(TypeError):
        classify_difficulty(value)


def test_unknown_bloom():
    with pytest.raises(ValueError):
        bloom_score("Inconnu")


def test_weighted_calculation():

    factors = DifficultyFactors(
        bloom=50,
        reasoning=60,
        technical=50,
        prerequisites=40,
        autonomy=30
    )

    report = calibrate_difficulty(
        factors, "Intermédiaire"
    )

    assert report.score == pytest.approx(49)
    assert report.aligned is True
    assert report.gap == 0


@pytest.mark.parametrize(
    "value,requested,estimated,gap",
    [
        (20, "Facile", "Facile", 0),
        (50, "Intermédiaire", "Intermédiaire", 0),
        (90, "Difficile", "Difficile", 0),
        (90, "Facile", "Difficile", 2),
        (20, "Difficile", "Facile", -2),
        (50, "Facile", "Intermédiaire", 1),
        (50, "Difficile", "Intermédiaire", -1)
    ]
)
def test_difficulty_alignment(
    value, requested, estimated, gap
):

    factors = DifficultyFactors(
        value, value, value, value, value
    )

    report = calibrate_difficulty(factors, requested)

    assert report.estimated_difficulty == estimated
    assert report.gap == gap
    assert report.aligned == (gap == 0)
    assert report.recommendation


def test_invalid_factor():
    with pytest.raises(ValueError):
        DifficultyFactors(101, 50, 50, 50, 50)


def test_invalid_requested_level():

    factors = DifficultyFactors(50, 50, 50, 50, 50)

    with pytest.raises(ValueError):
        calibrate_difficulty(factors, "Expert")


def test_serialization():

    factors = DifficultyFactors(50, 50, 50, 50, 50)

    report = calibrate_difficulty(
        factors, "intermediaire"
    ).to_dict()

    assert report["score"] == 50
    assert report["human_validation_required"] is True
    assert report["method"] == "weighted_heuristic_v1"
    assert sum(report["contributions"].values()) == 50
