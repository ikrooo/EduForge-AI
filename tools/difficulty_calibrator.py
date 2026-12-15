from dataclasses import dataclass, asdict
import math
import unicodedata


WEIGHTS = {
    "bloom": 0.30,
    "reasoning": 0.25,
    "technical": 0.20,
    "prerequisites": 0.15,
    "autonomy": 0.10
}

BLOOM_SCORES = {
    "memoriser": 10,
    "se souvenir": 10,
    "connaitre": 10,
    "comprendre": 25,
    "appliquer": 50,
    "analyser": 70,
    "evaluer": 85,
    "creer": 100
}

DIFFICULTY_LEVELS = (
    "Facile",
    "Intermédiaire",
    "Difficile"
)


def normalize(value):
    if not isinstance(value, str):
        raise TypeError("Une chaine de caracteres est attendue.")

    return "".join(
        char for char in unicodedata.normalize("NFKD", value)
        if not unicodedata.combining(char)
    ).casefold().strip()


def bloom_score(level):
    key = normalize(level)

    if key not in BLOOM_SCORES:
        raise ValueError(f"Niveau de Bloom inconnu : {level}")

    return BLOOM_SCORES[key]


def validate_score(value):
    if isinstance(value, bool):
        raise TypeError("Score booleen interdit.")

    if not isinstance(value, (int, float)):
        raise TypeError("Score numerique attendu.")

    if not math.isfinite(value) or not 0 <= value <= 100:
        raise ValueError("Le score doit etre compris entre 0 et 100.")

    return float(value)


@dataclass(frozen=True)
class DifficultyFactors:

    bloom: float
    reasoning: float
    technical: float
    prerequisites: float
    autonomy: float

    def __post_init__(self):
        for value in asdict(self).values():
            validate_score(value)


@dataclass(frozen=True)
class DifficultyReport:

    requested_difficulty: str
    estimated_difficulty: str
    score: float
    factors: dict
    contributions: dict
    aligned: bool
    gap: int
    recommendation: str
    method: str = "weighted_heuristic_v1"
    human_validation_required: bool = True

    def to_dict(self):
        return asdict(self)


def classify_difficulty(score):

    score = validate_score(score)

    if score < 35:
        return "Facile"

    if score < 70:
        return "Intermédiaire"

    return "Difficile"


def normalize_difficulty(level):

    normalized = normalize(level)

    for candidate in DIFFICULTY_LEVELS:
        if normalize(candidate) == normalized:
            return candidate

    raise ValueError(f"Difficulte inconnue : {level}")


def calibrate_difficulty(factors, requested):

    if not isinstance(factors, DifficultyFactors):
        raise TypeError("DifficultyFactors attendu.")

    requested = normalize_difficulty(requested)

    values = asdict(factors)

    contributions = {
        name: round(values[name] * weight, 4)
        for name, weight in WEIGHTS.items()
    }

    score = round(sum(contributions.values()), 4)

    estimated = classify_difficulty(score)

    gap = (
        DIFFICULTY_LEVELS.index(estimated)
        - DIFFICULTY_LEVELS.index(requested)
    )

    if gap == 0:
        recommendation = (
            "La difficulte estimee correspond au niveau demande."
        )

    elif gap > 0:
        recommendation = (
            "Simplifier le raisonnement, les operations "
            "ou les prerequis necessaires."
        )

    else:
        recommendation = (
            "Augmenter la complexite du raisonnement "
            "ou l'autonomie demandee."
        )

    return DifficultyReport(
        requested_difficulty=requested,
        estimated_difficulty=estimated,
        score=score,
        factors=values,
        contributions=contributions,
        aligned=(gap == 0),
        gap=gap,
        recommendation=recommendation
    )
