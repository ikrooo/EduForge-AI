from hashlib import sha256


def chunk_document(
    document: dict,
    chunk_size: int = 250,
    overlap: int = 40
) -> list[dict]:
    """Decoupe un document en passages avec references."""

    if chunk_size <= 0:
        raise ValueError("chunk_size doit etre positif.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap doit etre compris entre 0 et chunk_size - 1."
        )

    chunks = []

    document_id = sha256(
        (
            document["filename"]
            + document["full_text"]
        ).encode("utf-8")
    ).hexdigest()[:12]

    for section in document["sections"]:

        words = section["text"].split()

        start = 0

        while start < len(words):

            end = min(start + chunk_size, len(words))

            chunk_words = words[start:end]
            chunk_text = " ".join(chunk_words)

            chunk_id = (
                f"{document_id}_"
                f"{section['type']}_"
                f"{section['number']}_"
                f"{start}"
            )

            chunks.append({
                "chunk_id": chunk_id,
                "source": section["source"],
                "source_type": section["type"],
                "source_number": section["number"],
                "word_start": start,
                "word_end": end,
                "word_count": len(chunk_words),
                "text": chunk_text
            })

            if end == len(words):
                break

            start = end - overlap

    return chunks
