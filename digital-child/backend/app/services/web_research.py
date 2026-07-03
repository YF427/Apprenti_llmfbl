"""Acquisition web : recherche → extraction propre → score de fiabilité par domaine.

V1 : score de confiance statique par type de domaine.
V3 : remplacé par une réputation calibrée (services/trust.py).
"""
from urllib.parse import urlparse

import httpx
import trafilatura

try:
    from ddgs import DDGS  # nouveau nom du paquet
except ImportError:  # pragma: no cover
    from duckduckgo_search import DDGS  # ancien nom

from app.config import settings

DOMAIN_TRUST = {
    "wikipedia.org": 0.85, "arxiv.org": 0.9, "github.com": 0.8,
    "stackoverflow.com": 0.75, "paperswithcode.com": 0.85,
    "docs.python.org": 0.95, "developer.mozilla.org": 0.95,
}
DEFAULT_TRUST = 0.55


def domain_trust(url: str) -> float:
    host = urlparse(url).netloc.lower()
    for dom, t in DOMAIN_TRUST.items():
        if host.endswith(dom):
            return t
    return DEFAULT_TRUST


def search(query: str, max_results: int | None = None) -> list[dict]:
    max_results = max_results or settings.web_results_per_query
    try:
        with DDGS() as ddgs:
            hits = list(ddgs.text(query, max_results=max_results))
    except Exception:
        return []
    return [{"title": h.get("title", ""), "url": h.get("href", h.get("url", "")),
             "snippet": h.get("body", ""), "trust": domain_trust(h.get("href", h.get("url", "")))}
            for h in hits if h.get("href") or h.get("url")]


def fetch_clean(url: str) -> str:
    try:
        r = httpx.get(url, timeout=20.0, follow_redirects=True,
                      headers={"User-Agent": "DigitalChild/1.0 (research bot)"})
        r.raise_for_status()
        extracted = trafilatura.extract(r.text, include_comments=False,
                                        include_tables=True) or ""
        return extracted[:12000]
    except Exception:
        return ""


def gather(queries: list[str], per_query: int | None = None) -> list[dict]:
    """Recherche multi-requêtes → pages extraites, dédupliquées, triées par confiance."""
    seen: set[str] = set()
    sources: list[dict] = []
    for q in queries:
        for hit in search(q, per_query):
            if hit["url"] in seen:
                continue
            seen.add(hit["url"])
            content = fetch_clean(hit["url"])
            if len(content) > 300:
                sources.append({**hit, "content": content})
    sources.sort(key=lambda s: -s["trust"])
    return sources[:6]


def format_sources(sources: list[dict]) -> str:
    """Contexte [Sx] pour la leçon du professeur."""
    blocks = []
    for i, s in enumerate(sources, 1):
        blocks.append(f"[S{i}] {s['title']} — {s['url']} (fiabilité {s['trust']:.2f})\n"
                      f"{s['content'][:4000]}")
    return "\n\n---\n\n".join(blocks) if blocks else "(aucune source web disponible)"
