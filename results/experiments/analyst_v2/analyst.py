import json
from collections import Counter

from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from config import BASE_DIR, MAX_RETRIES
from tools.llm import get_llm

from agents.schemas import (
    BatchAnalysis,
    CourseAnalysis
)


PROMPT_PATH = BASE_DIR / "prompts" / "analyst.txt"


def normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def validate_sources(analysis, chunks):

    sources = {
        chunk["chunk_id"]: chunk["text"]
        for chunk in chunks
    }

    counts = Counter()

    for objective in analysis.objectives:

        source_id = objective.source_id

        if source_id not in sources:
            raise ValueError(
                f"Source inconnue : {source_id}"
            )

        evidence = normalize(objective.evidence)
        source_text = normalize(sources[source_id])

        if not evidence or evidence not in source_text:
            raise ValueError(
                f"Preuve absente : {objective.evidence}"
            )

        if normalize(objective.concept) not in evidence:
            raise ValueError(
                f"Notion absente de la preuve : "
                f"{objective.concept}"
            )

        counts[source_id] += 1

    if set(counts) != set(sources):
        raise ValueError(
            "Tous les passages doivent etre couverts."
        )

    if any(count > 2 for count in counts.values()):
        raise ValueError(
            "Maximum deux objectifs par passage."
        )


def analyze_batch(chunks, llm=None):

    if not chunks:
        raise ValueError("Aucun passage a analyser.")

    if len(chunks) > 2:
        raise ValueError("Maximum deux passages par groupe.")

    if llm is None:
        llm = get_llm()

    prompt = PROMPT_PATH.read_text(encoding="utf-8")

    model = llm.model_copy(
        update={"num_predict": 700}
    ).bind(
        format=BatchAnalysis.model_json_schema()
    )

    aliases = {
        f"P{i}": chunk["chunk_id"]
        for i, chunk in enumerate(chunks, start=1)
    }

    payload = [
        {
            "source_id": f"P{i}",
            "text": chunk["text"]
        }
        for i, chunk in enumerate(chunks, start=1)
    ]

    content = json.dumps(
        payload,
        ensure_ascii=False
    )

    feedback = ""
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):

        try:
            messages = [
                SystemMessage(content=prompt),
                HumanMessage(
                    content=(
                        "Passages a analyser :\n"
                        + content
                        + feedback
                    )
                )
            ]

            response = model.invoke(messages)

            analysis = BatchAnalysis.model_validate_json(
                response.content
            )

            for objective in analysis.objectives:

                alias = objective.source_id

                if alias not in aliases:
                    raise ValueError(
                        f"Identifiant invalide : {alias}"
                    )

                objective.source_id = aliases[alias]

            validate_sources(analysis, chunks)

            concepts = list(dict.fromkeys(
                objective.concept
                for objective in analysis.objectives
            ))

            return CourseAnalysis(
                title=analysis.title,
                concepts=concepts,
                objectives=analysis.objectives,
                summary=analysis.summary
            )

        except ValueError as error:

            last_error = error

            print(
                f"[ATTENTION] Tentative "
                f"{attempt}/{MAX_RETRIES} : {error}",
                flush=True
            )

            feedback = (
                "\nCorrection necessaire : "
                + str(error)[:400]
                + "\nUtilise uniquement les sources P1 et P2 "
                "effectivement fournies."
            )

    raise RuntimeError(
        f"Echec de validation : {last_error}"
    )


def analyze_course(chunks, batch_size=2, llm=None):

    if not chunks:
        raise ValueError("Le cours est vide.")

    if not 1 <= batch_size <= 2:
        raise ValueError(
            "batch_size doit etre egal a 1 ou 2."
        )

    concepts = {}
    objectives = []
    summaries = []
    titles = []
    seen_objectives = set()

    total_batches = (
        len(chunks) + batch_size - 1
    ) // batch_size

    for start in range(0, len(chunks), batch_size):

        batch = chunks[start:start + batch_size]
        number = start // batch_size + 1

        print(
            f"[ANALYSTE] Groupe "
            f"{number}/{total_batches}...",
            flush=True
        )

        result = analyze_batch(batch, llm=llm)

        titles.append(result.title)
        summaries.append(result.summary)

        for concept in result.concepts:
            concepts.setdefault(
                normalize(concept),
                concept
            )

        for objective in result.objectives:

            key = (
                normalize(objective.objective),
                objective.source_id
            )

            if key not in seen_objectives:
                objectives.append(objective.model_dump())
                seen_objectives.add(key)

        print(
            f"[OK] {len(result.concepts)} notions, "
            f"{len(result.objectives)} objectifs",
            flush=True
        )

    return {
        "course": chunks[0]["source"],
        "analyzed_chunks": len(chunks),
        "concepts": list(concepts.values()),
        "objectives": objectives,
        "section_titles": titles,
        "summary": "\n".join(summaries)
    }
