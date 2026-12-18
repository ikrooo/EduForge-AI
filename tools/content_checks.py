import json
import re

from difflib import SequenceMatcher
from functools import cache

from agents.analyst import normalize
from agents.critic_schemas import DetectedIssue

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise
)

from config import BASE_DIR


# Au-dela, l'enonce est considere comme recopie de l'exemple du prompt.
SEUIL_RECOPIE = 0.85


@cache
def enonce_exemple(fichier, champ):
    """Enonce de l'exemple JSON donne au modele dans le prompt."""

    texte = (BASE_DIR / "prompts" / fichier).read_text(encoding="utf-8")
    trouve = re.search(rf'"{champ}":\s*("(?:[^"\\]|\\.)*")', texte)

    return json.loads(trouve.group(1)) if trouve else ""


def similarite_exemple(item):
    """Similarite (0 a 1) entre l'enonce et l'exemple du prompt."""

    if isinstance(item, GeneratedQCM):
        enonce = item.content.question
        exemple = enonce_exemple("generator_qcm.txt", "question")
    elif isinstance(item, GeneratedExercise):
        enonce = item.content.statement
        exemple = enonce_exemple("generator_exercise.txt", "statement")
    else:
        return 0.0

    return SequenceMatcher(
        None, normalize(enonce), normalize(exemple), autojunk=False
    ).ratio()


def check_content(item):

    issues = []

    if similarite_exemple(item) > SEUIL_RECOPIE:

        issues.append(
            DetectedIssue(
                criterion="alignment",
                # Signale sans bloquer : le correcteur garde l'enonce.
                severity="mineure",
                description=(
                    "L'enonce recopie presque mot pour mot "
                    "l'exemple du prompt."
                ),
                suggestion=(
                    "Formuler une question propre au passage."
                )
            )
        )

    if isinstance(item, GeneratedQCM):

        question = item.content.question.strip()

        missing_context = re.search(
            r"(?:programme|code|script|algorithme|"
            r"expression|calcul|tableau|figure|"
            r"graphique)\s+suivant(?:e)?\s*[?:.]*$",
            question,
            flags=re.IGNORECASE
        )

        if missing_context:

            issues.append(
                DetectedIssue(
                    criterion="completeness",
                    severity="critique",
                    description=(
                        "La question annonce un element "
                        "suivant qui est absent de l'enonce."
                    ),
                    suggestion=(
                        "Inclure integralement l'element "
                        "annonce et les donnees necessaires."
                    )
                )
            )

    if isinstance(item, GeneratedExercise):

        code = item.content.solution_code

        if code.strip():

            try:
                compile(
                    code,
                    "<generated_code>",
                    "exec"
                )

            except (SyntaxError, ValueError):

                issues.append(
                    DetectedIssue(
                        criterion="accuracy",
                        severity="critique",
                        description=(
                            "Le code de solution contient "
                            "une erreur de syntaxe."
                        ),
                        suggestion=(
                            "Corriger la syntaxe du code Python."
                        )
                    )
                )

    return issues
