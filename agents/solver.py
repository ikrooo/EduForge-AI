import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from config import (
    BASE_DIR,
    MAX_RETRIES,
    OLLAMA_SOLVER_MODEL
)
from tools.llm import get_llm

from agents.critic_schemas import SolverResult
from agents.generation_schemas import GeneratedQCM


SOLVER_PROMPT_PATH = (
    BASE_DIR / "prompts" / "solver.txt"
)

SOLVER_MODEL = OLLAMA_SOLVER_MODEL


def solve_qcm(item: GeneratedQCM, llm=None):

    if llm is None:
        llm = get_llm().model_copy(
            update={"model": SOLVER_MODEL}
        )

    prompt = SOLVER_PROMPT_PATH.read_text(
        encoding="utf-8"
    )

    content = item.content

    # Ne jamais transmettre la bonne reponse
    # ni le corrige du generateur.

    payload = {
        "question": content.question,
        "option_a": content.option_a,
        "option_b": content.option_b,
        "option_c": content.option_c,
        "option_d": content.option_d
    }

    feedback = ""
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):

        model = llm.model_copy(
            update={
                "num_predict": 450,
                "temperature": 0.0
            }
        ).bind(
            format=SolverResult.model_json_schema()
        )

        try:

            response = model.invoke([
                SystemMessage(content=prompt),
                HumanMessage(
                    content=json.dumps(
                        payload,
                        ensure_ascii=False
                    ) + feedback
                )
            ])

            return SolverResult.model_validate_json(
                response.content
            )

        except ValueError as error:

            last_error = error

            print(
                f"[ATTENTION] Tentative "
                f"{attempt}/{MAX_RETRIES} : {error}",
                flush=True
            )

            feedback = (
                "\nErreur precedente : "
                + str(error)[:300]
                + "\nRespecte le schema JSON."
            )

    raise RuntimeError(
        f"Echec du solveur : {last_error}"
    )


def compare_answers(item, result):

    if result.status == "insufficient_information":
        return "missing_information"

    if result.status == "ambiguous":
        return "ambiguous_question"

    if result.answer != item.content.correct_answer:
        return "answer_mismatch"

    return "answer_agreement"
