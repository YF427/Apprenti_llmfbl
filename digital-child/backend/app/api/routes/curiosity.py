from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import KnowledgeGap, LearningGoal
from app.db.session import get_db
from app.schemas.core import GapOut, GoalOut
from app.workers.tasks import run_learning_cycle

router = APIRouter(prefix="/curiosity", tags=["curiosité"])


@router.get("/gaps", response_model=list[GapOut])
def gaps(status: str = "open", limit: int = 30, db: Session = Depends(get_db)):
    return db.scalars(select(KnowledgeGap).where(KnowledgeGap.status == status)
                      .order_by(KnowledgeGap.priority.desc()).limit(limit)).all()


@router.post("/gaps")
def create_gap(description: str, priority: float = 0.7,
               db: Session = Depends(get_db)):
    """L'humain peut souffler un sujet d'étude à l'enfant."""
    gap = KnowledgeGap(kind="user_flag", description=description,
                       priority=priority)
    db.add(gap)
    db.commit()
    return {"id": gap.id}


@router.get("/goals", response_model=list[GoalOut])
def goals(limit: int = 30, db: Session = Depends(get_db)):
    return db.scalars(select(LearningGoal)
                      .order_by(LearningGoal.created_at.desc()).limit(limit)).all()


@router.post("/cycle")
def trigger_cycle():
    """Déclencher immédiatement une session d'étude (sinon : périodique)."""
    task = run_learning_cycle.delay()
    return {"task_id": task.id, "status": "studying"}
