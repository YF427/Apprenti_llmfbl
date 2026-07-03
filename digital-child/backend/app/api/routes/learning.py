import os

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import EvalRun, SelfReport, TrainingExample
from app.db.session import get_db
from app.services.dataset_builder import export_jsonl
from app.workers.tasks import run_eval

router = APIRouter(prefix="/learning", tags=["dojo"])

EXPORT_DIR = os.environ.get("EXPORT_DIR", "/code/training_data")


@router.get("/dataset/stats")
def dataset_stats(db: Session = Depends(get_db)):
    rows = db.execute(select(TrainingExample.status,
                             func.count(TrainingExample.id))
                      .group_by(TrainingExample.status)).all()
    avg_q = db.scalar(select(func.avg(TrainingExample.quality))
                      .where(TrainingExample.status != "rejected"))
    return {"by_status": {s: n for s, n in rows},
            "avg_quality": round(float(avg_q), 2) if avg_q else None}


@router.post("/dataset/export")
def export(db: Session = Depends(get_db)):
    os.makedirs(EXPORT_DIR, exist_ok=True)
    n_train = export_jsonl(db, os.path.join(EXPORT_DIR, "train.jsonl"), "train")
    n_val = export_jsonl(db, os.path.join(EXPORT_DIR, "val.jsonl"), "val")
    db.commit()
    return {"train": n_train, "val": n_val, "dir": EXPORT_DIR}


@router.get("/evals")
def evals(limit: int = 10, db: Session = Depends(get_db)):
    rows = db.scalars(select(EvalRun).order_by(EvalRun.created_at.desc())
                      .limit(limit)).all()
    return [{"id": r.id, "suite": r.suite, "model": r.model_ref,
             "metrics": r.metrics, "at": r.created_at.isoformat()} for r in rows]


@router.post("/evals/run")
def trigger_eval():
    task = run_eval.delay()
    return {"task_id": task.id}


@router.get("/self-reports")
def self_reports(limit: int = 5, db: Session = Depends(get_db)):
    rows = db.scalars(select(SelfReport).order_by(SelfReport.created_at.desc())
                      .limit(limit)).all()
    return [{"id": r.id, "stats": r.stats, "weaknesses": r.weaknesses,
             "plan": r.plan, "brier": r.brier,
             "at": r.created_at.isoformat()} for r in rows]
