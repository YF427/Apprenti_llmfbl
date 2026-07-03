"""Les tâches Celery : le métabolisme de l'enfant.

- run_learning_cycle : un cycle d'étude complet (périodique + à la demande)
- ingest_document_task / ingest_url_task : perception asynchrone
- nightly_self_report : métacognition + alerte "prêt à entraîner"
- run_eval : suite d'ancrage
"""
import logging
from datetime import datetime

from sqlalchemy import func, select

from app.config import settings
from app.db.models import KnowledgeGap, LearningGoal, TrainingExample
from app.db.session import db_session
from app.services import gap_detector, web_research
from app.services.ingestion import ingest_file, ingest_text
from app.workers.celery_app import app

log = logging.getLogger("tasks")


@app.task(name="app.workers.tasks.run_learning_cycle")
def run_learning_cycle() -> dict:
    """Un battement de cœur : choisir quoi apprendre, puis l'apprendre."""
    from app.agents.curiosity import explore
    from app.agents.study import StudySession

    with db_session() as db:
        gap = gap_detector.pick_gap(db)
        if gap is not None:
            goal = gap_detector.gap_to_goal(db, gap)
        else:
            goal = explore(db)  # rien d'urgent → curiosité libre
        goal_id, question = goal.id, goal.question

    result: dict = {}
    try:
        with db_session() as db:
            goal = db.get(LearningGoal, goal_id)
            session = StudySession(db, goal, budget=settings.max_cycle_calls)
            result = session.run()
            goal.status = "done"
            goal.finished_at = datetime.utcnow()
            if goal.gap_id:
                gap = db.get(KnowledgeGap, goal.gap_id)
                if gap:
                    gap.status = "resolved"
    except Exception as e:
        log.exception("Cycle échoué")
        with db_session() as db:
            goal = db.get(LearningGoal, goal_id)
            if goal:
                goal.status = "failed"
        return {"status": "failed", "question": question, "error": str(e)}

    # Dataset prêt pour une nuit d'entraînement ?
    with db_session() as db:
        n_new = db.scalar(select(func.count(TrainingExample.id))
                          .where(TrainingExample.status == "new")) or 0
    if n_new >= settings.dataset_train_threshold:
        log.warning("🎓 %d exemples prêts — lancez `make train` (V4 : automatique)", n_new)
        result["train_ready"] = True

    return {"status": "done", "question": question, **result}


@app.task(name="app.workers.tasks.ingest_document_task")
def ingest_document_task(path: str, filename: str) -> dict:
    with db_session() as db:
        doc = ingest_file(db, path, filename)
        return {"document_id": doc.id, "status": doc.status, "meta": doc.meta}


@app.task(name="app.workers.tasks.ingest_url_task")
def ingest_url_task(url: str, trust: float | None = None) -> dict:
    content = web_research.fetch_clean(url)
    if len(content) < 200:
        return {"status": "failed", "reason": "extraction vide"}
    with db_session() as db:
        doc = ingest_text(db, content, title=url, origin=url, source_type="url",
                          trust=trust if trust is not None else web_research.domain_trust(url))
        return {"document_id": doc.id, "status": doc.status}


@app.task(name="app.workers.tasks.nightly_self_report")
def nightly_self_report() -> dict:
    from app.agents.metacognition import self_report
    with db_session() as db:
        report = self_report(db)
        return {"report_id": report.id, "brier": report.brier,
                "n_weaknesses": len(report.weaknesses or [])}


@app.task(name="app.workers.tasks.run_eval")
def run_eval() -> dict:
    from app.services.evaluation import run_anchor_eval
    with db_session() as db:
        run = run_anchor_eval(db)
        return {"eval_id": run.id, "metrics": run.metrics}
