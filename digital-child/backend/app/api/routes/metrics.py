from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (Document, Episode, KnowledgeGap, LearningGoal,
                           TrainingExample)
from app.db.session import get_db
from app.services import belief_graph

router = APIRouter(prefix="/metrics", tags=["dashboard"])


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    def count(model, *where):
        q = select(func.count(model.id))
        for w in where:
            q = q.where(w)
        return db.scalar(q) or 0

    recent_goals = db.scalars(select(LearningGoal)
                              .order_by(LearningGoal.created_at.desc())
                              .limit(5)).all()
    recent_episodes = db.scalars(select(Episode)
                                 .order_by(Episode.created_at.desc())
                                 .limit(5)).all()
    return {
        "documents": count(Document),
        "episodes": count(Episode),
        "open_gaps": count(KnowledgeGap, KnowledgeGap.status == "open"),
        "goals_done": count(LearningGoal, LearningGoal.status == "done"),
        "dataset_ready": count(TrainingExample, TrainingExample.status == "new"),
        "graph": belief_graph.stats(db),
        "current_studies": [
            {"topic": g.topic, "status": g.status,
             "at": g.created_at.isoformat()} for g in recent_goals],
        "recent_learnings": [
            {"kind": e.kind, "synthesis": (e.synthesis or "")[:220],
             "salience": e.salience, "at": e.created_at.isoformat()}
            for e in recent_episodes],
    }
