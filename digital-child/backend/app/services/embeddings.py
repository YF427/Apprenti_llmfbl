"""Embeddings via Ollama (ou tout serveur exposant /api/embeddings)."""
import httpx

from app.config import settings


def _mock_embed(text: str) -> list[float]:
    """Embeddings pseudo-aléatoires déterministes (mode démo)."""
    import hashlib
    import random
    seed = int(hashlib.sha256(text.encode()).hexdigest()[:16], 16)
    rng = random.Random(seed)
    vec = [rng.gauss(0, 1) for _ in range(settings.embed_dim)]
    norm = sum(v * v for v in vec) ** 0.5
    return [v / norm for v in vec]


def embed(texts: list[str]) -> list[list[float]]:
    if settings.llm_mode == "mock":
        return [_mock_embed(t) for t in texts]
    out: list[list[float]] = []
    with httpx.Client(timeout=60.0) as client:
        for t in texts:
            r = client.post(f"{settings.embed_base_url}/api/embeddings",
                            json={"model": settings.embed_model,
                                  "prompt": t[:8000]})
            r.raise_for_status()
            out.append(r.json()["embedding"])
    return out


def embed_one(text: str) -> list[float]:
    return embed([text])[0]


def cosine(a: list[float], b: list[float]) -> float:
    num = sum(x * y for x, y in zip(a, b))
    da = sum(x * x for x in a) ** 0.5
    db = sum(y * y for y in b) ** 0.5
    return num / (da * db) if da and db else 0.0
