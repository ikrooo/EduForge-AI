import hashlib
import itertools
import random
import re

from dataclasses import dataclass

from agents.generation_schemas import GeneratedQCM
from tools.difficulty_estimator import estimate_content_difficulty
from tools.difficulty_calibrator import normalize


LETTERS = ("A", "B", "C", "D")

OPTION_FIELDS = {
    "A": "option_a",
    "B": "option_b",
    "C": "option_c",
    "D": "option_d"
}


@dataclass(frozen=True)
class QCMVariant:

    variant_id: str
    original_id: str
    seed: int
    position: int
    option_mapping: dict
    item: GeneratedQCM
    difficulty_report: dict

    def to_dict(self):

        return {
            "variant_id": self.variant_id,
            "original_id": self.original_id,
            "variant_type": "option_shuffle",
            "seed": self.seed,
            "position": self.position,
            "option_mapping": self.option_mapping,
            "content": self.item.model_dump(mode="json"),
            "difficulty_report": self.difficulty_report,
            "human_validation_required": True
        }


def get_options(item):

    return {
        letter: getattr(item.content, field)
        for letter, field in OPTION_FIELDS.items()
    }


def check_shuffle_compatibility(item):

    if not isinstance(item, GeneratedQCM):
        raise TypeError("GeneratedQCM attendu.")

    options = get_options(item)

    texts = [
        item.content.question,
        item.content.explanation,
        *options.values()
    ]

    patterns = (
        r"\b(?:reponse|option|proposition|choix)\s+[abcd]\b",
        r"\b[abcd]\s+(?:et|ou)\s+[abcd]\b",
        r"\b(?:ci-dessus|ci-dessous|precedente|suivante)\b",
        r"\b(?:toutes|aucune)\s+(?:les|des)\s+(?:reponses|propositions)\b",
        r"\ball of the above\b",
        r"\bnone of the above\b",
        r"\b[abcd]\s+(?:is|est)\s+(?:correct|correcte|incorrect|incorrecte)\b",
        r"(?:^|\n)\s*[abcd]\s*[.):]"
    )

    for text in texts:

        normalized = normalize(text)

        if any(
            re.search(pattern, normalized)
            for pattern in patterns
        ):
            raise ValueError(
                "Reference aux positions des reponses detectee."
            )

    if len({normalize(value) for value in options.values()}) != 4:

        raise ValueError("Propositions non distinctes.")

    return True


def generate_qcm_variants(item, count=3, seed=42):

    check_shuffle_compatibility(item)

    if type(count) is not int or not 1 <= count <= 23:
        raise ValueError("Le nombre de variantes doit etre de 1 a 23.")

    if type(seed) is not int:
        raise TypeError("La graine doit etre un entier.")

    original_options = get_options(item)

    original_correct = item.content.correct_answer

    permutations = [
        order
        for order in itertools.permutations(LETTERS)
        if order != LETTERS
    ]

    rng = random.Random(seed)

    selected = rng.sample(permutations, count)

    variants = []

    for position, order in enumerate(selected, 1):

        mapping = dict(zip(LETTERS, order))

        updates = {
            OPTION_FIELDS[new_letter]: original_options[old_letter]
            for new_letter, old_letter in mapping.items()
        }

        new_correct = next(
            new_letter
            for new_letter, old_letter in mapping.items()
            if old_letter == original_correct
        )

        updates["correct_answer"] = new_correct

        fingerprint = hashlib.sha256(
            (
                item.question_id
                + "|"
                + "|".join(order)
            ).encode("utf-8")
        ).hexdigest()[:16]

        variant_id = f"QCM-V-{fingerprint}"

        payload = item.model_dump(mode="python")

        payload["question_id"] = variant_id
        payload["status"] = "pending_review"
        payload["content"].update(updates)

        variant_item = GeneratedQCM.model_validate(payload)

        difficulty = estimate_content_difficulty(
            variant_item
        )

        variants.append(
            QCMVariant(
                variant_id=variant_id,
                original_id=item.question_id,
                seed=seed,
                position=position,
                option_mapping=mapping,
                item=variant_item,
                difficulty_report=difficulty.to_dict()
            )
        )

    return variants
