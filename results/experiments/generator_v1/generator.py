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
