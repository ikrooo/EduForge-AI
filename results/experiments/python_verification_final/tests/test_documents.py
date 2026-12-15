import pytest
import pymupdf

from config import COURSES_DIR
from tools.document_loader import load_document
from tools.chunker import chunk_document


def test_pdf_extraction():
    document = load_document(
        COURSES_DIR / "cours_test_python.pdf"
    )

    assert document["format"] == "PDF"
    assert document["section_count"] == 3
    assert "range(5)" in document["full_text"]


def test_pptx_extraction():
    document = load_document(
        COURSES_DIR / "cours_test_ia.pptx"
    )

    assert document["format"] == "PPTX"
    assert document["section_count"] == 3
    assert "F1-score" in document["full_text"]


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_document(tmp_path / "absent.pdf")


def test_unsupported_format(tmp_path):
    path = tmp_path / "test.txt"
    path.write_text("Document de test")

    with pytest.raises(ValueError):
        load_document(path)


def test_empty_pdf(tmp_path):
    path = tmp_path / "empty.pdf"

    with pymupdf.open() as document:
        document.new_page()
        document.save(str(path))

    with pytest.raises(ValueError):
        load_document(path)


def test_corrupted_pdf(tmp_path):
    path = tmp_path / "corrupted.pdf"
    path.write_bytes(b"Invalid PDF content")

    with pytest.raises(pymupdf.FileDataError):
        load_document(path)


def test_chunking_references():
    document = load_document(
        COURSES_DIR / "cours_test_python.pdf"
    )

    chunks = chunk_document(document)

    assert len(chunks) == 3

    assert all(
        chunk["source"] == document["filename"]
        for chunk in chunks
    )

    assert [
        chunk["source_number"]
        for chunk in chunks
    ] == [1, 2, 3]


def test_chunk_size_and_overlap():
    text = " ".join(
        f"mot{i}" for i in range(600)
    )

    document = {
        "filename": "long_course.pdf",
        "full_text": text,
        "sections": [{
            "source": "long_course.pdf",
            "type": "page",
            "number": 1,
            "text": text
        }]
    }

    chunks = chunk_document(
        document,
        chunk_size=250,
        overlap=40
    )

    assert len(chunks) == 3

    assert all(
        chunk["word_count"] <= 250
        for chunk in chunks
    )

    first_words = chunks[0]["text"].split()
    second_words = chunks[1]["text"].split()

    assert first_words[-40:] == second_words[:40]
    assert chunks[-1]["word_end"] == 600


def test_unique_chunk_ids():
    document = load_document(
        COURSES_DIR / "cours_test_python.pdf"
    )

    chunks = chunk_document(
        document,
        chunk_size=10,
        overlap=2
    )

    ids = [chunk["chunk_id"] for chunk in chunks]

    assert len(ids) == len(set(ids))


def test_invalid_chunk_parameters():
    document = load_document(
        COURSES_DIR / "cours_test_python.pdf"
    )

    with pytest.raises(ValueError):
        chunk_document(
            document,
            chunk_size=100,
            overlap=100
        )
