from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Claim, Concept
from app.db.session import get_db
from app.services import belief_graph
from app.services.rag import retrieve

router = APIRouter(prefix="/knowledge", tags=["world model"])


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    return belief_graph.stats(db)


@router.get("/concepts")
def concepts(limit: int = 50, db: Session = Depends(get_db)):
    rows = db.scalars(select(Concept).order_by(Concept.updated_at.desc())
                      .limit(limit)).all()
    return [{"name": c.name, "summary": c.summary[:200], "confidence": c.confidence,
             "is_stub": c.is_stub} for c in rows]


@router.get("/beliefs")
def beliefs(status: str | None = None, limit: int = 50,
            db: Session = Depends(get_db)):
    q = select(Claim).order_by(Claim.updated_at.desc()).limit(limit)
    if status:
        q = select(Claim).where(Claim.status == status).order_by(
            Claim.updated_at.desc()).limit(limit)
    rows = db.scalars(q).all()
    return [{"subject": c.subject, "predicate": c.predicate, "object": c.object,
             "confidence": c.confidence, "status": c.status,
             "n_evidence": len(c.evidence or [])} for c in rows]


@router.get("/search")
def search(q: str, k: int = 5):
    """Interroger directement la mémoire sémantique."""
    return retrieve(q, k=k)
