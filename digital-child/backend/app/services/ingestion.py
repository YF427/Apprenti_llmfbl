"""Perception : PDF / texte / URL → nettoyage → chunks → embeddings → Qdrant + SQL.

L'ingestion n'est pas un stockage passif : chaque document indexé peut ensuite
déclencher des lacunes 'stub_concept' et des exercices (la lecture EST une leçon).
"""
import re

from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.db import vector
from app.db.models import Chunk, Document
from app.services.embeddings import embed

CHUNK_CHARS = 3200   # ~800 tokens
OVERLAP = 480        # ~15 %


def clean(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_chunks(text: str) -> list[str]:
    """Découpage sémantique simple : paragraphes regroupés en fenêtres avec recouvrement."""
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks, buf = [], ""
    for p in paras:
        if len(buf) + len(p) > CHUNK_CHARS and buf:
            chunks.append(buf.strip())
            buf = buf[-OVERLAP:] + "\n" + p  # recouvrement
        else:
            buf += "\n\n" + p
    if buf.strip():
        chunks.append(buf.strip())
    return [c for c in chunks if len(c) > 80]


def extract_pdf(path: str) -> str:
    reader = PdfReader(path)
    return "\n\n".join((page.extract_text() or "") for page in reader.pages)


def ingest_text(db: Session, text: str, *, title: str, origin: str,
                source_type: str, trust: float = 0.6) -> Document:
    doc = Document(source_type=source_type, origin=origin, title=title, trust=trust)
    db.add(doc)
    db.flush()
    chunks = split_chunks(clean(text))
    if not chunks:
        doc.status = "failed"
        return doc
    vectors = embed(chunks)
    payloads = [{"text": c, "doc_id": doc.id, "title": title,
                 "source_type": source_type, "trust": trust, "ord": i}
                for i, c in enumerate(chunks)]
    vector.upsert("semantic_chunks", vectors, payloads)
    for i, c in enumerate(chunks):
        db.add(Chunk(document_id=doc.id, ord=i, text=c))
    doc.status = "indexed"
    doc.meta = {"n_chunks": len(chunks), "n_chars": len(text)}
    return doc


def ingest_file(db: Session, path: str, filename: str) -> Document:
    if filename.lower().endswith(".pdf"):
        text = extract_pdf(path)
    else:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
    return ingest_text(db, text, title=filename, origin=path,
                       source_type="pdf" if filename.lower().endswith(".pdf") else "text",
                       trust=0.8)  # documents utilisateur : confiance élevée
