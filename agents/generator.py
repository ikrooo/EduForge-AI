from tools.content_normalizer import normalize_qcm
import json

from uuid import uuid4

from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from config import BASE_DIR, MAX_RETRIES
from tools.llm import get_llm

from agents.schemas import LearningObjective

from agents.generation_schemas import (
    QCMContent,
    GeneratedQCM,
    Difficulty
)

from agents.analyst import (
    normalize,
    concept_in_evidence
)


QCM_PROMPT_PATH = (
    BASE_DIR / "prompts" / "generator_qcm.txt"
)


def validate_input(objective, chunk):

    if objective.source_id != chunk["chunk_id"]:
        raise ValueError(
            "L'objectif et le passage ne correspondent pas."
        )

    if normalize(objective.evidence) not in normalize(
        chunk["text"]
    ):
        raise ValueError(
            "La preuve est absente du passage source."
        )

    if not concept_in_evidence(
        objective.concept,
        chunk["text"]
    ):
        raise ValueError(
            "La notion est absente du passage."
        )


def generate_qcm(
    objective: LearningObjective,
    chunk: dict,
    difficulty: Difficulty = "Facile",
    llm=None
) -> GeneratedQCM:

    validate_input(objective, chunk)

    if difficulty not in (
        "Facile", "Intermédiaire", "Difficile"
    ):
        raise ValueError("Difficulte invalide.")

    if llm is None:
        llm = get_llm()

    prompt = QCM_PROMPT_PATH.read_text(
        encoding="utf-8"
    )

    payload = {
        "concept": objective.concept,
        "objective": objective.objective,
        "bloom_level": objective.bloom_level,
        "difficulty": difficulty,
        "passage": chunk["text"]
    }

    feedback = ""
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):

        model = llm.model_copy(
            update={
                "num_predict": 600,
                "temperature": min(
                    0.1 + 0.2 * (attempt - 1),
                    0.5
                )
            }
        ).bind(
            format=QCMContent.model_json_schema()
        )

        try:

            response = model.invoke([
                SystemMessage(content=prompt),
                HumanMessage(
                    content=(
                        json.dumps(
                            payload,
                            ensure_ascii=False
                        )
                        + feedback
                    )
                )
            ])

            content = QCMContent.model_validate_json(
                response.content
            )

            content = normalize_qcm(content)

            return GeneratedQCM(
                question_id=(
                    "QCM-" + uuid4().hex[:12]
                ),
                content=content,
                concept=objective.concept,
                learning_objective=objective.objective,
                bloom_level=objective.bloom_level,
                difficulty=difficulty,
                source_id=chunk["chunk_id"],
                source_file=chunk["source"],
                source_type=chunk["source_type"],
                source_number=chunk["source_number"],
                evidence=objective.evidence
            )

        except ValueError as error:

            last_error = error

            print(
                f"[ATTENTION] Tentative "
                f"{attempt}/{MAX_RETRIES} : {error}",
                flush=True
            )

            feedback = (
                "\n\nCorrige la reponse precedente."
                "\nErreur : "
                + str(error)[:300]
                + "\nRespecte exactement le schema JSON."
            )

    raise RuntimeError(
        f"Echec de generation du QCM : {last_error}"
    )


from agents.generation_schemas import (
    ExerciseContent,
    GeneratedExercise,
    ExerciseType
)


EXERCISE_PROMPT_PATH = (
    BASE_DIR / "prompts" / "generator_exercise.txt"
)


def generate_exercise(
    objective: LearningObjective,
    chunk: dict,
    exercise_type: ExerciseType = "theorique",
    difficulty: Difficulty = "Intermédiaire",
    llm=None
) -> GeneratedExercise:

    validate_input(objective, chunk)

    if exercise_type not in (
        "theorique", "pratique"
    ):
        raise ValueError("Type d'exercice invalide.")

    if difficulty not in (
        "Facile", "Intermédiaire", "Difficile"
    ):
        raise ValueError("Difficulte invalide.")

    if llm is None:
        llm = get_llm()

    prompt = EXERCISE_PROMPT_PATH.read_text(
        encoding="utf-8"
    )

    payload = {
        "exercise_type": exercise_type,
        "concept": objective.concept,
        "objective": objective.objective,
        "bloom_level": objective.bloom_level,
        "difficulty": difficulty,
        "passage": chunk["text"]
    }

    feedback = ""
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):

        model = llm.model_copy(
            update={
                "num_predict": 800,
                "temperature": min(
                    0.1 + 0.2 * (attempt - 1),
                    0.5
                )
            }
        ).bind(
            format=ExerciseContent.model_json_schema()
        )

        try:

            response = model.invoke([
                SystemMessage(content=prompt),
                HumanMessage(
                    content=(
                        json.dumps(
                            payload,
                            ensure_ascii=False
                        )
                        + feedback
                    )
                )
            ])

            content = ExerciseContent.model_validate_json(
                response.content
            )

            if content.solution_code.strip():

                compile(
                    content.solution_code,
                    "<generated_code>",
                    "exec"
                )

            return GeneratedExercise(
                question_id=(
                    "EX-" + uuid4().hex[:12]
                ),
                question_type=exercise_type,
                content=content,
                concept=objective.concept,
                learning_objective=objective.objective,
                bloom_level=objective.bloom_level,
                difficulty=difficulty,
                source_id=chunk["chunk_id"],
                source_file=chunk["source"],
                source_type=chunk["source_type"],
                source_number=chunk["source_number"],
                evidence=objective.evidence
            )

        except (ValueError, SyntaxError) as error:

            last_error = error

            print(
                f"[ATTENTION] Tentative "
                f"{attempt}/{MAX_RETRIES} : {error}",
                flush=True
            )

            feedback = (
                "\n\nCorrige la reponse precedente."
                "\nErreur : "
                + str(error)[:300]
                + "\nRespecte le schema JSON."
                + "\nLe code Python doit etre syntaxiquement valide."
            )

    raise RuntimeError(
        f"Echec de generation : {last_error}"
    )


from agents.generation_schemas import (
    SummaryContent,
    GeneratedSummary
)


SUMMARY_PROMPT_PATH = (
    BASE_DIR / "prompts" / "generator_summary.txt"
)


def generate_summary(
    objective: LearningObjective,
    chunk: dict,
    llm=None
) -> GeneratedSummary:

    validate_input(objective, chunk)

    if llm is None:
        llm = get_llm()

    prompt = SUMMARY_PROMPT_PATH.read_text(
        encoding="utf-8"
    )

    payload = {
        "concept": objective.concept,
        "objective": objective.objective,
        "bloom_level": objective.bloom_level,
        "passage": chunk["text"]
    }

    feedback = ""
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):

        model = llm.model_copy(
            update={
                "num_predict": 750,
                "temperature": min(
                    0.1 + 0.2 * (attempt - 1),
                    0.5
                )
            }
        ).bind(
            format=SummaryContent.model_json_schema()
        )

        try:

            response = model.invoke([
                SystemMessage(content=prompt),
                HumanMessage(
                    content=(
                        json.dumps(
                            payload,
                            ensure_ascii=False
                        )
                        + feedback
                    )
                )
            ])

            content = SummaryContent.model_validate_json(
                response.content
            )

            return GeneratedSummary(
                summary_id=(
                    "SUM-" + uuid4().hex[:12]
                ),
                content=content,
                concept=objective.concept,
                learning_objective=objective.objective,
                bloom_level=objective.bloom_level,
                source_id=chunk["chunk_id"],
                source_file=chunk["source"],
                source_type=chunk["source_type"],
                source_number=chunk["source_number"],
                evidence=objective.evidence
            )

        except ValueError as error:

            last_error = error

            print(
                f"[ATTENTION] Tentative "
                f"{attempt}/{MAX_RETRIES} : {error}",
                flush=True
            )

            feedback = (
                "\n\nCorrige la reponse precedente."
                "\nErreur : "
                + str(error)[:300]
                + "\nRespecte exactement le schema JSON."
            )

    raise RuntimeError(
        f"Echec de generation de la fiche : {last_error}"
    )
