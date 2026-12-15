import re

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise
)

from tools.difficulty_calibrator import (
    DifficultyFactors,
    calibrate_difficulty,
    bloom_score,
    normalize
)


REASONING_RULES = {
    90: r"\b(concevoir|optimiser|demontrer|justifier et comparer)\b",
    70: r"\b(analyser|comparer|justifier|evaluer|diagnostiquer)\b",
    50: r"\b(calculer|resoudre|determiner|appliquer|predire|ecrire)\b",
    40: r"\b(resultat|sortie|affiche|execution)\b"
}

TECHNICAL_PATTERNS = (
    r"\b(for|while|boucle|iteration)\b",
    r"\b(if|elif|else|condition)\b",
    r"\b(fonction|function|def|recursivite)\b",
    r"\b(calcul|calculer|equation|formule)\b",
    r"\b(algorithme|programme|script|code)\b",
    r"\b(derivee|integrale|matrice)\b",
    r"\b(tension|courant|resistance|puissance)\b",
    r"\b(chiffrement|authentification|protocole)\b",
    r"\b(rendement|optimisation|regression)\b"
)

PREREQUISITE_PATTERNS = (
    r"\b(variable|variables)\b",
    r"\b(condition|conditions|conditionnelle)\b",
    r"\b(boucle|boucles|iteration)\b",
    r"\b(fonction|fonctions)\b",
    r"\b(liste|listes|tableau|dictionnaire)\b",
    r"\b(equation|equations|formule)\b",
    r"\b(tension|voltage)\b",
    r"\b(courant|intensite)\b",
    r"\b(resistance|resistances)\b",
    r"\b(puissance|energie)\b",
    r"\b(chiffrement|cryptographie)\b",
    r"\b(authentification|autorisation)\b",
    r"\b(cout|budget|rentabilite)\b"
)


def count_patterns(text, patterns):
    return sum(
        bool(re.search(pattern, text))
        for pattern in patterns
    )


def estimate_factors(item):

    if isinstance(item, GeneratedQCM):
        statement = item.content.question
        autonomy = 20

    elif isinstance(item, GeneratedExercise):
        statement = item.content.statement

        autonomy = (
            70 if item.question_type == "pratique"
            else 50
        )

    else:
        raise TypeError(
            "Seuls les QCM et exercices sont pris en charge."
        )

    text = normalize(statement)

    bloom = bloom_score(item.bloom_level)

    reasoning = 15

    for score, pattern in REASONING_RULES.items():
        if re.search(pattern, text):
            reasoning = max(reasoning, score)

    if re.search(
        r"\b(puis|ensuite|egalement|finalement)\b",
        text
    ):
        reasoning += 10

    reasoning = min(100, reasoning)

    technical_count = count_patterns(
        text, TECHNICAL_PATTERNS
    )

    technical = min(
        100,
        10 + 15 * technical_count
    )

    if "```" in statement:
        technical = min(100, technical + 20)

    prerequisite_count = count_patterns(
        text, PREREQUISITE_PATTERNS
    )

    prerequisites = min(
        100,
        10 + 15 * prerequisite_count
    )

    if re.search(
        r"\b(sans aide|sans indication|concevoir)\b",
        text
    ):
        autonomy = min(100, autonomy + 20)

    if re.search(
        r"\b(indice|formule fournie|etapes fournies)\b",
        text
    ):
        autonomy = max(0, autonomy - 20)

    return DifficultyFactors(
        bloom=bloom,
        reasoning=reasoning,
        technical=technical,
        prerequisites=prerequisites,
        autonomy=autonomy
    )


def estimate_content_difficulty(item):

    factors = estimate_factors(item)

    return calibrate_difficulty(
        factors,
        item.difficulty
    )
