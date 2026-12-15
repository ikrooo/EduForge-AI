import hashlib
import re
from dataclasses import dataclass

import dspy

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise
)

from optimization.lm_config import create_lm

from tools.difficulty_calibrator import normalize
from tools.difficulty_estimator import estimate_content_difficulty


NUMBER_PATTERN = re.compile(
    r"\d+(?:[.,]\d+)?"
)

CODE_PATTERN = re.compile(
    r"```.*?```",
    re.DOTALL
)

INLINE_CODE_PATTERN = re.compile(
    r"(?<!`)`[^`\n]+`(?!`)"
)


class SemanticReformulation(dspy.Signature):
    """
    Reformuler un enonce pedagogique en francais.

    Conserver exactement son sens, les donnees numeriques,
    les conditions, les contraintes et le travail demande.

    Ne pas ajouter de nouvelle question.
    Ne pas reveler la solution.
    Ne pas modifier les blocs de code.
    Ne pas modifier les expressions informatiques.

    Retourner uniquement le nouvel enonce.
    """

    statement: str = dspy.InputField(
        desc="Enonce pedagogique original."
    )

    concept: str = dspy.InputField(
        desc="Concept pedagogique a conserver."
    )

    reformulated_statement: str = dspy.OutputField(
        desc="Nouvel enonce equivalent."
    )


@dataclass(frozen=True)
class SemanticVariant:

    variant_id: str
    original_id: str
    item: object
    difficulty_report: dict
    original_difficulty_report: dict

    def to_dict(self):

        return {
            "variant_id": self.variant_id,
            "original_id": self.original_id,
            "variant_type": "semantic",
            "content": self.item.model_dump(mode="json"),
            "difficulty_report": self.difficulty_report,
            "original_difficulty_report":
                self.original_difficulty_report,
            "semantic_equivalence_verified": False,
            "human_validation_required": True
        }


def get_statement(item):

    if isinstance(item, GeneratedQCM):
        return item.content.question

    if isinstance(item, GeneratedExercise):
        return item.content.statement

    raise TypeError("Type de contenu non pris en charge.")


def validate_reformulation(original, candidate):

    if not isinstance(candidate, str):
        raise TypeError("Reformulation non textuelle.")

    candidate = candidate.strip()

    if len(candidate) < 15:
        raise ValueError("Reformulation trop courte.")

    if normalize(original) == normalize(candidate):
        raise ValueError("Reformulation identique.")

    if NUMBER_PATTERN.findall(original) != \
            NUMBER_PATTERN.findall(candidate):

        raise ValueError("Donnees numeriques modifiees.")

    if CODE_PATTERN.findall(original) != \
            CODE_PATTERN.findall(candidate):

        raise ValueError("Blocs de code modifies.")

    if INLINE_CODE_PATTERN.findall(original) != \
            INLINE_CODE_PATTERN.findall(candidate):

        raise ValueError("Code en ligne modifie.")

    if original.count("```") != candidate.count("```"):
        raise ValueError("Structure du code modifiee.")

    if candidate.casefold() in {
        "{answer}",
        "{reformulated_statement}",
        "[answer]"
    }:
        raise ValueError("Placeholder non remplace.")

    if re.search(
        r"\{\s*[a-zA-Z_][a-zA-Z0-9_]*\s*\}",
        candidate
    ):
        raise ValueError(
            "Placeholder non remplace dans l'enonce."
        )

    return candidate


def build_semantic_variant(item, candidate):

    original = get_statement(item)

    candidate = validate_reformulation(
        original, candidate
    )

    field = (
        "question"
        if isinstance(item, GeneratedQCM)
        else "statement"
    )

    payload = item.model_dump(mode="python")

    payload["content"][field] = candidate

    fingerprint = hashlib.sha256(
        (
            item.question_id
            + "|"
            + candidate
        ).encode("utf-8")
    ).hexdigest()[:16]

    variant_id = f"SEM-V-{fingerprint}"

    payload["question_id"] = variant_id
    payload["status"] = "pending_review"

    variant_item = type(item).model_validate(payload)

    original_report = estimate_content_difficulty(
        item
    )

    variant_report = estimate_content_difficulty(
        variant_item
    )

    if (
        original_report.estimated_difficulty
        != variant_report.estimated_difficulty
    ):
        raise ValueError(
            "La classe de difficulte estimee a change."
        )

    return SemanticVariant(
        variant_id=variant_id,
        original_id=item.question_id,
        item=variant_item,
        difficulty_report=variant_report.to_dict(),
        original_difficulty_report=original_report.to_dict()
    )


class SemanticVariantService:

    def __init__(self, lm=None, predictor=None):

        self.lm = (
            lm if lm is not None
            else create_lm(
                temperature=0.2,
                max_tokens=512
            )
        )

        self.predictor = (
            predictor if predictor is not None
            else dspy.Predict(SemanticReformulation)
        )

    def generate(self, item):

        original = get_statement(item)

        with dspy.context(lm=self.lm):

            prediction = self.predictor(
                statement=original,
                concept=item.concept
            )

        candidate = getattr(
            prediction,
            "reformulated_statement",
            None
        )

        return build_semantic_variant(
            item, candidate
        )
