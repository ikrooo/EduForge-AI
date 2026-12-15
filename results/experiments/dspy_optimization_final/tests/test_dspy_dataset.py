from collections import Counter
from copy import deepcopy

import pytest

from optimization.dataset import (
    DOMAINS,
    SEED,
    load_reference_dataset,
    validate_dataset,
    split_dataset,
    validate_splits,
    load_split
)


@pytest.fixture
def rows():
    return load_reference_dataset()


@pytest.fixture
def splits(rows):
    return split_dataset(rows)


def test_reference_dataset(rows):
    assert len(rows) == 50
    assert validate_dataset(rows)


def test_unique_identifiers(rows):
    ids = [row["id"] for row in rows]
    assert len(set(ids)) == 50


def test_balanced_domains(rows):
    counts = Counter(row["domain"] for row in rows)
    assert set(counts) == DOMAINS
    assert set(counts.values()) == {10}


@pytest.mark.parametrize(
    "name,size",
    [
        ("train", 30),
        ("validation", 10),
        ("test", 10)
    ]
)
def test_split_sizes(splits, name, size):
    assert len(splits[name]) == size


@pytest.mark.parametrize(
    "name,count",
    [
        ("train", 6),
        ("validation", 2),
        ("test", 2)
    ]
)
def test_stratification(splits, name, count):

    counts = Counter(
        row["domain"] for row in splits[name]
    )

    assert set(counts) == DOMAINS
    assert set(counts.values()) == {count}


def test_no_overlap(splits):

    ids = [
        {row["id"] for row in examples}
        for examples in splits.values()
    ]

    assert ids[0].isdisjoint(ids[1])
    assert ids[0].isdisjoint(ids[2])
    assert ids[1].isdisjoint(ids[2])


def test_no_data_loss(rows, splits):

    original = {row["id"] for row in rows}

    separated = {
        row["id"]
        for examples in splits.values()
        for row in examples
    }

    assert original == separated


def test_reproducibility(rows):
    assert split_dataset(rows, SEED) == split_dataset(rows, SEED)


def test_original_dataset_preserved(rows):

    original = deepcopy(rows)

    split_dataset(rows)

    assert rows == original


def test_duplicate_id_rejected(rows):

    rows[1]["id"] = rows[0]["id"]

    with pytest.raises(ValueError):
        validate_dataset(rows)


def test_duplicate_question_rejected(rows):

    rows[1]["question"] = rows[0]["question"]

    with pytest.raises(ValueError):
        validate_dataset(rows)


def test_missing_example_rejected(rows):

    with pytest.raises(ValueError):
        validate_dataset(rows[:-1])


def test_empty_field_rejected(rows):

    rows[0]["answer"] = ""

    with pytest.raises(ValueError):
        validate_dataset(rows)


def test_invalid_domain_rejected(rows):

    rows[0]["domain"] = "inconnu"

    with pytest.raises(ValueError):
        validate_dataset(rows)


def test_invalid_split_rejected(splits):

    splits["train"].pop()

    with pytest.raises(ValueError):
        validate_splits(splits)


@pytest.mark.parametrize(
    "name",
    ["train", "validation", "test"]
)
def test_saved_split(splits, name):

    assert load_split(name) == splits[name]


def test_invalid_split_name():

    with pytest.raises(ValueError):
        load_split("unknown")
