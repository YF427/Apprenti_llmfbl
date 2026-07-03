"""Mémoire vectorielle (Qdrant) — collections :
- semantic_chunks : documents, pages web, fiches de savoir
- episodic_memory : épisodes vécus (saillance en payload)
- concepts        : embeddings de concepts (liage automatique)
"""
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (Distance, FieldCondition, Filter,
                                  MatchValue, PointStruct, VectorParams)

from app.config import settings

COLLECTIONS = ["semantic_chunks", "episodic_memory", "concepts"]

_client: QdrantClient | None = None


def client() -> QdrantClient:
    global _client
    if _client is None:
        if settings.qdrant_url.startswith("local:"):
            # Qdrant embarqué (mode démo/dev, mono-processus, sans serveur)
            _client = QdrantClient(path=settings.qdrant_url[len("local:"):])
        else:
            _client = QdrantClient(url=settings.qdrant_url)
    return _client


def ensure_collections() -> None:
    c = client()
    existing = {col.name for col in c.get_collections().collections}
    for name in COLLECTIONS:
        if name not in existing:
            c.create_collection(
                collection_name=name,
                vectors_config=VectorParams(size=settings.embed_dim, distance=Distance.COSINE),
            )


def upsert(collection: str, vectors: list[list[float]], payloads: list[dict],
           ids: list[str] | None = None) -> list[str]:
    ids = ids or [str(uuid.uuid4()) for _ in vectors]
    client().upsert(
        collection_name=collection,
        points=[PointStruct(id=i, vector=v, payload=p)
                for i, v, p in zip(ids, vectors, payloads)],
    )
    return ids


def search(collection: str, vector: list[float], limit: int = 5,
           where: dict | None = None) -> list[dict]:
    flt = None
    if where:
        flt = Filter(must=[FieldCondition(key=k, match=MatchValue(value=v))
                           for k, v in where.items()])
    hits = client().query_points(collection_name=collection, query=vector,
                                 limit=limit, query_filter=flt).points
    return [{"id": h.id, "score": h.score, **(h.payload or {})} for h in hits]
