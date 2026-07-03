"""Curiosité, étage 1 : sélection de la lacune à étudier.

priorité = valeur d'usage × incertitude × centralité / coût — approximée en V1
par le champ `priority` posé à la création, avec un léger vieillissement
(les lacunes ignorées remontent doucement : effet 'ça me trotte dans la tête').
"""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import KnowledgeGap, LearningGoal
from app.prompts import system as P
from app.services import llm

AGING_PER_DAY = 0.01
MAX_PRIORITY = 0.99


def pick_gap(db: Session) -> KnowledgeGap | None:
    gaps = db.scalars(select(KnowledgeGap)
                      .where(KnowledgeGap.status == "open")
                      .order_by(KnowledgeGap.priority.desc())
                      .limit(20)).all()
    if not gaps:
        return None
    # vieillissement doux
    for g in gaps:
        age_days = (datetime.utcnow() - g.created_at).days
        g.priority = min(MAX_PRIORITY, g.priority + age_days * AGING_PER_DAY)
    gaps.sort(key=lambda g: -g.priority)
    return gaps[0]


def gap_to_goal(db: Session, gap: KnowledgeGap) -> LearningGoal:
    """Une lacune devient un objectif d'étude actionnable (plan compris)."""
    try:
        spec = llm.student().chat_json([
            {"role": "system", "content": P.GAP_TO_GOAL},
            {"role": "user", "content": f"Lacune ({gap.kind}) : {gap.description}\n"
                                        f"Contexte : {gap.context}"},
        ])
    except Exception:
        spec = {"topic": gap.description[:80], "question": gap.description,
                "plan_steps": ["rechercher", "synthétiser", "s'exercer"]}
    goal = LearningGoal(gap_id=gap.id, topic=spec.get("topic", "")[:200],
                        question=spec.get("question", gap.description),
                        plan={"steps": spec.get("plan_steps", [])},
                        value_score=gap.priority, status="active")
    gap.status = "in_progress"
    db.add(goal)
    db.flush()
    return goal
