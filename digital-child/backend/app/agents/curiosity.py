"""Curiosité, étage 2 : quand aucune lacune n'attend, l'enfant explore.

Exploration = zone proximale de développement : un sujet adjacent aux concepts
récemment appris, à valeur d'usage plausible.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Concept, KnowledgeGap, LearningGoal, Message
from app.prompts import system as P
from app.services import llm


def state_summary(db: Session) -> str:
    concepts = db.scalars(select(Concept).order_by(Concept.updated_at.desc())
                          .limit(15)).all()
    gaps = db.scalars(select(KnowledgeGap).where(KnowledgeGap.status == "open")
                      .limit(10)).all()
    msgs = db.scalars(select(Message).where(Message.role == "user")
                      .order_by(Message.created_at.desc()).limit(10)).all()
    return (
        "Concepts récents : " + ", ".join(c.name for c in concepts) + "\n"
        "Lacunes ouvertes : " + "; ".join(g.description[:80] for g in gaps) + "\n"
        "Questions récentes des humains : " + "; ".join(m.content[:80] for m in msgs)
    )


def explore(db: Session) -> LearningGoal:
    try:
        idea = llm.student().chat_json([
            {"role": "system", "content": P.CURIOSITY_GOALS},
            {"role": "user", "content": state_summary(db)},
        ])
    except Exception:
        idea = {"topic": "fondamentaux de l'apprentissage automatique",
                "question": "Quels sont les concepts fondamentaux que je devrais maîtriser ?",
                "value": 0.4}
    gap = KnowledgeGap(kind="exploration",
                       description=f"Exploration : {idea.get('topic', '')} — "
                                   f"{idea.get('why', '')}"[:500],
                       priority=float(idea.get("value", 0.4)), status="in_progress")
    db.add(gap)
    db.flush()
    goal = LearningGoal(gap_id=gap.id, topic=idea.get("topic", "")[:200],
                        question=idea.get("question", idea.get("topic", "")),
                        value_score=float(idea.get("value", 0.4)), status="active")
    db.add(goal)
    db.flush()
    return goal
