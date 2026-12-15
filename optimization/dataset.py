import json
import random

from collections import Counter, defaultdict
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "dspy"

SEED = 42

DOMAINS = {
    "mathematiques",
    "python",
    "cybersecurite",
    "genie_electrique",
    "management"
}

FIELDS = {
    "id",
    "domain",
    "passage",
    "question",
    "answer"
}


def validate_dataset(rows):

    if not isinstance(rows, list) or len(rows) != 50:
        raise ValueError("Le dataset doit contenir 50 exemples.")

    for row in rows:

        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError("Structure d'exemple invalide.")

        if not all(
            isinstance(value, str) and value.strip()
            for value in row.values()
        ):
            raise ValueError("Champ vide ou non textuel.")

    ids = [row["id"] for row in rows]

    if len(set(ids)) != len(ids):
        raise ValueError("Identifiants dupliques.")

    questions = [
        " ".join(row["question"].casefold().split())
        for row in rows
    ]

    if len(set(questions)) != len(questions):
        raise ValueError("Questions dupliquees.")

    counts = Counter(row["domain"] for row in rows)

    if set(counts) != DOMAINS:
        raise ValueError("Domaines invalides.")

    if any(count != 10 for count in counts.values()):
        raise ValueError("Repartition desequilibree.")

    return True


def load_reference_dataset():

    path = DATA_DIR / "reference_dataset.json"

    rows = json.loads(path.read_text(encoding="utf-8"))

    validate_dataset(rows)

    return rows


def split_dataset(rows, seed=SEED):

    validate_dataset(rows)

    rng = random.Random(seed)

    grouped = defaultdict(list)

    for row in rows:
        grouped[row["domain"]].append(row.copy())

    splits = {
        "train": [],
        "validation": [],
        "test": []
    }

    for domain in sorted(grouped):

        examples = sorted(
            grouped[domain],
            key=lambda row: row["id"]
        )

        rng.shuffle(examples)

        splits["train"].extend(examples[:6])
        splits["validation"].extend(examples[6:8])
        splits["test"].extend(examples[8:])

    for examples in splits.values():
        rng.shuffle(examples)

    validate_splits(splits)

    return splits


def validate_splits(splits):

    expected = {
        "train": (30, 6),
        "validation": (10, 2),
        "test": (10, 2)
    }

    if set(splits) != set(expected):
        raise ValueError("Ensembles invalides.")

    all_rows = []

    for name, (size, per_domain) in expected.items():

        rows = splits[name]

        if len(rows) != size:
            raise ValueError(f"Taille incorrecte : {name}")

        counts = Counter(row["domain"] for row in rows)

        if set(counts) != DOMAINS:
            raise ValueError(f"Domaines incomplets : {name}")

        if any(
            count != per_domain
            for count in counts.values()
        ):
            raise ValueError(f"Repartition incorrecte : {name}")

        all_rows.extend(rows)

    validate_dataset(all_rows)

    return True


def save_splits(splits):

    validate_splits(splits)

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    for name, rows in splits.items():

        path = DATA_DIR / f"{name}.json"

        path.write_text(
            json.dumps(rows, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )


def load_split(name):

    if name not in {"train", "validation", "test"}:
        raise ValueError("Nom d'ensemble invalide.")

    path = DATA_DIR / f"{name}.json"

    return json.loads(path.read_text(encoding="utf-8"))
