from tools.content_checks import check_content
import json

from uuid import uuid4

from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from config import BASE_DIR, MAX_RETRIES
from tools.llm import get_llm

from agents.critic_schemas import (
    CriticContent,
    CriticReport
)

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary
)

from agents.analyst import (
    normalize,
    concept_in_evidence
)


CRITIC_PROMPT_PATH = (
    BASE_DIR / "prompts" / "critic.txt"
)

ACCEPTANCE_THRESHOLD = 85.0


def decide(evaluation: CriticContent):

    score = evaluation.scores.weighted_score()

    blocking_issue = any(
        issue.severity in ("majeure", "critique")
        for issue in evaluation.issues
    )

    accepted = (
        score >= ACCEPTANCE_THRESHOLD
        and evaluation.scores.accuracy >= 9
        and evaluation.scores.alignment >= 8
        and evaluation.scores.completeness >= 8
        and not blocking_issue
    )

    return (
        "accepted_by_critic"
        if accepted
        else "needs_revision"
    )


def evaluate_content(
    item: GeneratedQCM | GeneratedExercise | GeneratedSummary,
    chunk: dict,
    iteration: int = 1,
    llm=None,
    solver_evidence=None
) -> CriticReport:

    if iteration < 1:
        raise ValueError("Iteration invalide.")

    if item.source_id != chunk["chunk_id"]:
        raise ValueError("Reference source incorrecte.")

    if normalize(item.evidence) not in normalize(
        chunk["text"]
    ):
        raise ValueError("Preuve absente de la source.")

    if not concept_in_evidence(
        item.concept,
        chunk["text"]
    ):
        raise ValueError("Notion absente de la source.")

    if isinstance(item, GeneratedSummary):

        content_id = item.summary_id
        content_type = "fiche_revision"
        difficulty = "Non specifiee"

    else:

        content_id = item.question_id
        content_type = item.question_type
        difficulty = item.difficulty

    if llm is None:
        llm = get_llm()

    prompt = CRITIC_PROMPT_PATH.read_text(
        encoding="utf-8"
    )

    payload = {
        "content_type": content_type,
        "concept": item.concept,
        "objective": item.learning_objective,
        "bloom_level": item.bloom_level,
        "difficulty": difficulty,
        "source_passage": chunk["text"],
        "source_evidence": item.evidence,
        "generated_content": item.content.model_dump()
    }

    if solver_evidence is not None:
        payload["independent_solver"] = solver_evidence

    feedback = ""
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):

        model = llm.model_copy(
            update={
                "num_predict": 1000,
                "temperature": 0.0
            }
        ).bind(
            format=CriticContent.model_json_schema()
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

            evaluation = CriticContent.model_validate_json(
                response.content
            )

            deterministic_issues = check_content(item)

            if deterministic_issues:

                scores = evaluation.scores.model_dump()

                for issue in deterministic_issues:
                    scores[issue.criterion] = min(
                        scores[issue.criterion], 3
                    )

                evaluation = CriticContent.model_validate({
                    "scores": scores,
                    "issues": [
                        issue.model_dump()
                        for issue in (
                            deterministic_issues
                            + evaluation.issues
                        )[:8]
                    ],
                    "feedback": (
                        "Des anomalies ont ete detectees "
                        "par les controles Python. "
                        + evaluation.feedback
                    )[:700]
                })

            return CriticReport(
                review_id="REV-" + uuid4().hex[:12],
                content_id=content_id,
                evaluation=evaluation,
                global_score=(
                    evaluation.scores.weighted_score()
                ),
                decision=decide(evaluation),
                source_id=item.source_id,
                iteration=iteration
            )

        except ValueError as error:

            last_error = error

            print(
                f"[ATTENTION] Tentative "
                f"{attempt}/{MAX_RETRIES} : {error}",
                flush=True
            )

            feedback = (
                "\n\nLa reponse precedente est invalide."
                "\nErreur : "
                + str(error)[:300]
                + "\nRespecte le schema JSON."
                + "\nJustifie les scores insuffisants."
            )

    raise RuntimeError(
        f"Echec de l'evaluation critique : {last_error}"
    )
