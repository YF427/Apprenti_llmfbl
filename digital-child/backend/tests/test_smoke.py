"""Tests de fumée : imports, chunking, extraction JSON, calcul de saillance."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_imports():
    from app import config  # noqa
    from app.db import models  # noqa
    from app.prompts import system  # noqa
    from app.services import llm  # noqa
    assert config.settings.embed_dim > 0


def test_chunking():
    from app.services.ingestion import split_chunks
    text = "\n\n".join(f"Paragraphe {i}. " + "mot " * 200 for i in range(10))
    chunks = split_chunks(text)
    assert len(chunks) >= 2
    assert all(len(c) > 80 for c in chunks)


def test_extract_json():
    from app.services.llm import extract_json
    assert extract_json('Voici : ```json\n{"a": 1}\n```')["a"] == 1
    assert extract_json('<think>hum</think>{"confidence": 0.7}')["confidence"] == 0.7
    assert extract_json('blabla {"x": {"y": 2}} fin')["x"]["y"] == 2


def test_cosine():
    from app.services.embeddings import cosine
    assert abs(cosine([1, 0], [1, 0]) - 1.0) < 1e-9
    assert abs(cosine([1, 0], [0, 1])) < 1e-9
