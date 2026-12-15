from tools.content_normalizer import normalize_qcm
import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from config import BASE_DIR, MAX_RETRIES
from tools.llm import get_llm

from agents.critic_schemas import HybridReview

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary,
    QCMContent,
    ExerciseContent,
    SummaryContent
)

from tools.content_checks import check_content


CORRECTOR_PROMPT_PATH = (
    BASE_DIR / "prompts" / "corrector.txt"
)


def correct_content(
    item,
    chunk,
    review: HybridReview,
    llm=None
):

    if isinstance(item, GeneratedQCM):
        schema = QCMContent
        content_id = item.question_id

    elif isinstance(item, GeneratedExercise):
        schema = ExerciseContent
        content_id = item.question_id

    elif isinstance(item, GeneratedSummary):
        schema = SummaryContent
        content_id = item.summary_id

    else:
        raise TypeError("Type de contenu non supporte.")

    if review.content_id != content_id:
        raise ValueError("Rapport critique incompatible.")

    if item.source_id != chunk["chunk_id"]:
        raise ValueError("Passage source incompatible.")

    if llm is None:
        llm = get_llm()

    prompt = CORRECTOR_PROMPT_PATH.read_text(
        encoding="utf-8"
    )

    payload = {
        "content_type": getattr(
            item, "question_type", "fiche_revision"
        ),
        "concept": item.concept,
        "objective": item.learning_objective,
        "bloom_level": item.bloom_level,
        "difficulty": getattr(
            item, "difficulty", "Non specifiee"
        ),
        "source_passage": chunk["text"],
        "issues": [
            issue.model_dump()
            for issue in review.final_issues
        ],
        "scores": (
            review.critic_report.evaluation
            .scores.model_dump()
        )
    }

    if review.solver_result is not None:
        payload["solver_feedback"] = (
            review.solver_result.reasoning
        )

    feedback = ""
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):

        model = llm.model_copy(
            update={
                "num_predict": 1000,
                "temperature": min(
                    0.1 + 0.2 * (attempt - 1),
                    0.5
                )
            }
        ).bind(
            format=schema.model_json_schema()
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

            corrected = schema.model_validate_json(
                response.content
            )

            if isinstance(corrected, QCMContent):
                corrected = normalize_qcm(corrected)

            if (
                corrected.model_dump()
                == item.content.model_dump()
            ):
                raise ValueError(
                    "Le contenu n'a pas ete modifie."
                )

            data = item.model_dump()
            data["content"] = corrected.model_dump()
            data["status"] = "pending_review"

            updated_item = type(item).model_validate(data)

            issues = check_content(updated_item)

            blocking = [
                issue for issue in issues
                if issue.severity in (
                    "majeure", "critique"
                )
            ]

            if blocking:
                raise ValueError(
                    "; ".join(
                        issue.description
                        for issue in blocking
                    )
                )

            return updated_item

        except (ValueError, SyntaxError) as error:

            last_error = error

            print(
                f"[CORRECTEUR] Tentative "
                f"{attempt}/{MAX_RETRIES} : {error}",
                flush=True
            )

            feedback = (
                "\nErreur precedente : "
                + str(error)[:400]
                + "\nCorrige cette erreur."
                + "\nRespecte le schema JSON."
            )

    raise RuntimeError(
        f"Echec de correction : {last_error}"
    )
