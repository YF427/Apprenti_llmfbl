"""Métacognition : l'enfant se regarde apprendre.

Rapport périodique : statistiques réelles → auto-diagnostic LLM → plan
d'amélioration → nouvelles lacunes. La calibration (Brier) est calculée sur
les messages dont la correction a été confirmée (feedback humain ou juge).
"""
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (Episode, KnowledgeGap, LearningGoal, Message,
                           SelfReport, TrainingExample)
from app.prompts import system as P
from app.services import llm


def compute_stats(db: Session, days: int = 7) -> dict:
    since = datetime.utcnow() - timedelta(days=days)
    n_episodes = db.scalar(select(func.count(Episode.id))
                           .where(Episode.created_at >= since)) or 0
    n_goals_done = db.scalar(select(func.count(LearningGoal.id))
                             .where(LearningGoal.status == "done",
                                    LearningGoal.created_at >= since)) or 0
    n_examples = db.scalar(select(func.count(TrainingExample.id))
                           .where(TrainingExample.status.in_(["new", "exported"]),
                                  TrainingExample.created_at >= since)) or 0
    open_gaps = db.scalar(select(func.count(KnowledgeGap.id))
                          .where(KnowledgeGap.status == "open")) or 0

    graded = db.scalars(select(Message).where(
        Message.role == "assistant", Message.confidence.is_not(None),
        Message.correct.is_not(None), Message.created_at >= since)).all()
    brier = None
    if graded:
        brier = round(sum((m.confidence - (1.0 if m.correct else 0.0)) ** 2
                          for m in graded) / len(graded), 3)
    avg_conf = db.scalar(select(func.avg(Message.confidence)).where(
        Message.role == "assistant", Message.created_at >= since))

    return {"period_days": days, "episodes": n_episodes, "goals_done": n_goals_done,
            "dataset_added": n_examples, "open_gaps": open_gaps,
            "graded_answers": len(graded), "brier": brier,
            "avg_declared_confidence": round(float(avg_conf), 3) if avg_conf else None}


def self_report(db: Session) -> SelfReport:
    stats = compute_stats(db)
    try:
        diag = llm.teacher(0).chat_json([
            {"role": "system", "content": P.SELF_REPORT},
            {"role": "user", "content": f"Statistiques de la période : {stats}"},
        ])
    except Exception:
        diag = {"strengths": [], "weaknesses": [], "biases": [], "plan": []}

    report = SelfReport(stats=stats, weaknesses=diag.get("weaknesses", []),
                        plan=diag.get("plan", []), brier=stats.get("brier"))
    db.add(report)

    # Le plan d'amélioration sème des lacunes → la boucle se referme
    for item in diag.get("plan", [])[:3]:
        action = item.get("action", "") if isinstance(item, dict) else str(item)
        if action:
            db.add(KnowledgeGap(kind="user_flag",
                                description=f"Plan métacognitif : {action}"[:500],
                                context={"from_report": True}, priority=0.6))
    return report
