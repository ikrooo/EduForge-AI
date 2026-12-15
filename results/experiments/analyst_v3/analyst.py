import re
import unicodedata

from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from config import BASE_DIR, MAX_RETRIES
from tools.llm import get_llm

from agents.schemas import (
    PassageAnalysis,
    LearningObjective,
    CourseAnalysis
)


PROMPT_PATH = BASE_DIR / "prompts" / "analyst.txt"


def normalize(text):
    return " ".join(text.casefold().split())


def lexical_words(text):
    """Normalise les accents et les pluriels simples."""

    text = unicodedata.normalize(
        "NFKD", text.casefold()
    )

    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )

    words = re.findall(r"\w+", text)

    return {
        word.rstrip("s")
        if len(word) > 3
        else word
        for word in words
    }


def concept_in_evidence(concept, evidence):
    """Verifie la presence lexicale des termes."""

    concept_words = lexical_words(concept)
    evidence_words = lexical_words(evidence)

    return bool(concept_words) and (
        concept_words <= evidence_words
    )


def validate_sources(analysis, chunks):

    sources = {
        chunk["chunk_id"]: chunk["text"]
        for chunk in chunks
    }

    for objective in analysis.objectives:

        if objective.source_id not in sources:
            raise ValueError("Source inconnue.")

        evidence = normalize(objective.evidence)

        source_text = normalize(
            sources[objective.source_id]
        )

        if not evidence or evidence not in source_text:
            raise ValueError(
                f"Preuve absente : {objective.evidence}"
            )

        if not concept_in_evidence(
            objective.concept,
            sources[objective.source_id]
        ):
            raise ValueError(
                f"Notion absente du passage : "
                f"{objective.concept}"
            )


def analyze_passage(chunk, llm=None):

    if llm is None:
        llm = get_llm()

    prompt = PROMPT_PATH.read_text(
        encoding="utf-8"
    )

    feedback = ""
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):

        raw_response = ""

        temperature = min(
            0.2 * (attempt - 1), 0.4
        )

        model = llm.model_copy(
            update={
                "num_predict": 350,
                "temperature": temperature
            }
        ).bind(
            format=PassageAnalysis.model_json_schema()
        )

        try:

            response = model.invoke([
                SystemMessage(content=prompt),
                HumanMessage(
                    content=(
                        "Passage du cours :\\n"
                        + chunk["text"]
                        + feedback
                    )
                )
            ])

            raw_response = response.content

            result = PassageAnalysis.model_validate_json(
                raw_response
            )

            objective = LearningObjective(
                objective=result.objective,
                concept=result.concept,
                bloom_level=result.bloom_level,
                source_id=chunk["chunk_id"],
                evidence=result.evidence
            )

            analysis = CourseAnalysis(
                title=chunk["source"],
                concepts=[objective.concept],
                objectives=[objective],
                summary=objective.objective
            )

            validate_sources(analysis, [chunk])

            return objective

        except ValueError as error:

            last_error = error

            print(
                f"[ATTENTION] Tentative "
                f"{attempt}/{MAX_RETRIES} : {error}",
                flush=True
            )

            feedback = (
                "\\n\\nLa reponse precedente est invalide."
                "\\nReponse precedente : "
                + str(raw_response)[:700]
                + "\\nErreur : "
                + str(error)[:300]
                + "\\nChoisis comme concept un mot ou "
                  "une courte expression recopiee "
                  "directement du passage."
                + "\\nRecopie une preuve textuelle exacte."
                + "\\nCorrige la reponse en JSON."
            )

    raise RuntimeError(
        f"Echec du passage {chunk['chunk_id']} : "
        f"{last_error}"
    )


def analyze_batch(chunks, llm=None):

    if not chunks:
        raise ValueError("Aucun passage a analyser.")

    objectives = [
        analyze_passage(chunk, llm)
        for chunk in chunks
    ]

    return CourseAnalysis(
        title=chunks[0]["source"],
        concepts=list(dict.fromkeys(
            obj.concept for obj in objectives
        )),
        objectives=objectives,
        summary=" ".join(
            obj.objective for obj in objectives
        )
    )


def analyze_course(chunks, batch_size=1, llm=None):

    if not chunks:
        raise ValueError("Le cours est vide.")

    if batch_size <= 0:
        raise ValueError(
            "batch_size doit etre positif."
        )

    concepts = {}
    objectives = []

    for index, chunk in enumerate(chunks, start=1):

        print(
            f"[ANALYSTE] Passage "
            f"{index}/{len(chunks)} "
            f"- {chunk['source_type']} "
            f"{chunk['source_number']}...",
            flush=True
        )

        objective = analyze_passage(
            chunk,
            llm=llm
        )

        objectives.append(
            objective.model_dump()
        )

        concepts.setdefault(
            normalize(objective.concept),
            objective.concept
        )

        print(
            f"[OK] Notion : {objective.concept} "
            f"| Bloom : {objective.bloom_level}",
            flush=True
        )

    return {
        "course": chunks[0]["source"],
        "analyzed_chunks": len(chunks),
        "concepts": list(concepts.values()),
        "objectives": objectives,
        "section_titles": list(concepts.values()),
        "summary": "\n".join(
            obj["objective"]
            for obj in objectives
        )
    }
