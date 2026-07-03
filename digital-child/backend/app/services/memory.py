"""Mémoire épisodique : ce que l'enfant a vécu.

saillance = 0.5·surprise + 0.3·nouveauté + 0.2·utilité — détermine ce qui
sera consolidé (V2 : sommeil) et ce qui sera oublié.
"""
from sqlalchemy.orm import Session

from app.db import vector
from app.db.models import Episode
from app.services.embeddings import embed_one


def record_episode(db: Session, *, kind: str, synthesis: str, trace: dict,
                   surprise: float = 0.5, usefulness: float = 0.5,
                   goal_id: str | None = None) -> Episode:
    novelty = surprise  # V1 : approximation ; V2 : distance aux épisodes voisins
    salience = round(0.5 * surprise + 0.3 * novelty + 0.2 * usefulness, 3)
    ep = Episode(goal_id=goal_id, kind=kind, synthesis=synthesis,
                 trace=trace, surprise=surprise, salience=salience)
    db.add(ep)
    db.flush()
    if synthesis:
        vec = embed_one(synthesis)
        vector.upsert("episodic_memory", [vec],
                      [{"text": synthesis[:2000], "kind": kind,
                        "salience": salience, "episode_id": ep.id}],
                      ids=[ep.id])
    return ep
