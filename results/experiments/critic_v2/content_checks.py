import re

from agents.critic_schemas import DetectedIssue

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise
)


def check_content(item):

    issues = []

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
