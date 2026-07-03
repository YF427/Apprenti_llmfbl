"""Schéma relationnel complet du Digital Child (SQLAlchemy 2.0).

Tables = les organes persistants de l'organisme :
documents/chunks (perception), concepts/claims (graphe de croyances),
knowledge_gaps/learning_goals (curiosité), episodes (mémoire épisodique),
training_examples (la Forge), debates, eval_runs/model_versions (le Dojo),
self_reports (métacognition), conversations/messages (dialogue).
"""
import uuid
from datetime import datetime

from sqlalchemy import (JSON, Boolean, DateTime, Float, ForeignKey, Integer,
                        String, Text)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def uid() -> str:
    return str(uuid.uuid4())


def now() -> datetime:
    return datetime.utcnow()


class Base(DeclarativeBase):
    pass


# ── Perception ──────────────────────────────────────────────────────────
class Document(Base):
    __tablename__ = "documents"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    source_type: Mapped[str] = mapped_column(String)  # pdf|text|url|synthesis
    origin: Mapped[str] = mapped_column(Text)         # chemin ou URL
    title: Mapped[str] = mapped_column(Text, default="")
    trust: Mapped[float] = mapped_column(Float, default=0.6)  # fiabilité source
    status: Mapped[str] = mapped_column(String, default="pending")  # pending|indexed|failed
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Chunk(Base):
    __tablename__ = "chunks"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"))
    ord: Mapped[int] = mapped_column(Integer, default=0)
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


# ── Graphe de croyances (world model) ───────────────────────────────────
class Concept(Base):
    __tablename__ = "concepts"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String, unique=True, index=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[float] = mapped_column(Float, default=0.3)
    degree: Mapped[int] = mapped_column(Integer, default=0)   # nb de croyances liées
    is_stub: Mapped[bool] = mapped_column(Boolean, default=True)  # cité mais jamais étudié
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)


class Claim(Base):
    """Croyance probabiliste : (sujet, relation, objet) + confiance + provenance."""
    __tablename__ = "claims"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    subject: Mapped[str] = mapped_column(String, index=True)
    predicate: Mapped[str] = mapped_column(String)
    object: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    evidence: Mapped[list] = mapped_column(JSON, default=list)  # [{source, quote, trust}]
    status: Mapped[str] = mapped_column(String, default="active")  # active|contested|retired
    half_life_days: Mapped[float] = mapped_column(Float, default=365.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)


# ── Curiosité ───────────────────────────────────────────────────────────
class KnowledgeGap(Base):
    __tablename__ = "knowledge_gaps"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    kind: Mapped[str] = mapped_column(String)  # low_confidence|contradiction|stub_concept|eval_failure|user_flag|exploration
    description: Mapped[str] = mapped_column(Text)
    context: Mapped[dict] = mapped_column(JSON, default=dict)
    priority: Mapped[float] = mapped_column(Float, default=0.5)
    status: Mapped[str] = mapped_column(String, default="open")  # open|in_progress|resolved|frozen
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class LearningGoal(Base):
    __tablename__ = "learning_goals"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    gap_id: Mapped[str | None] = mapped_column(ForeignKey("knowledge_gaps.id"), nullable=True)
    topic: Mapped[str] = mapped_column(Text)
    question: Mapped[str] = mapped_column(Text)
    plan: Mapped[dict] = mapped_column(JSON, default=dict)
    value_score: Mapped[float] = mapped_column(Float, default=0.5)
    status: Mapped[str] = mapped_column(String, default="pending")  # pending|active|done|failed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


# ── Mémoire épisodique ──────────────────────────────────────────────────
class Episode(Base):
    __tablename__ = "episodes"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    goal_id: Mapped[str | None] = mapped_column(ForeignKey("learning_goals.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String, default="study")  # study|chat|consolidation|eval
    synthesis: Mapped[str] = mapped_column(Text, default="")   # la fiche de savoir
    trace: Mapped[dict] = mapped_column(JSON, default=dict)    # déroulé complet
    surprise: Mapped[float] = mapped_column(Float, default=0.5)
    salience: Mapped[float] = mapped_column(Float, default=0.5)
    consolidated: Mapped[bool] = mapped_column(Boolean, default=False)  # V2
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


# ── La Forge (dataset) ──────────────────────────────────────────────────
class TrainingExample(Base):
    __tablename__ = "training_examples"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    messages: Mapped[list] = mapped_column(JSON)  # format chat [{role, content}]
    source: Mapped[str] = mapped_column(String, default="teacher")  # teacher|debate|user|replay
    teacher_model: Mapped[str] = mapped_column(String, default="")
    episode_id: Mapped[str | None] = mapped_column(ForeignKey("episodes.id"), nullable=True)
    scores: Mapped[dict] = mapped_column(JSON, default=dict)  # rubrique du Critique
    quality: Mapped[float] = mapped_column(Float, default=0.0)
    split: Mapped[str] = mapped_column(String, default="train")  # train|val
    status: Mapped[str] = mapped_column(String, default="new")   # new|exported|trained|rejected
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


# ── Débats (V3, table prête dès V1) ─────────────────────────────────────
class Debate(Base):
    __tablename__ = "debates"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    question: Mapped[str] = mapped_column(Text)
    transcript: Mapped[list] = mapped_column(JSON, default=list)
    verdict: Mapped[dict] = mapped_column(JSON, default=dict)
    disagreement: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


# ── Le Dojo (évaluation & versions) ─────────────────────────────────────
class EvalRun(Base):
    __tablename__ = "eval_runs"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    suite: Mapped[str] = mapped_column(String, default="anchor")
    model_ref: Mapped[str] = mapped_column(String)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)  # {accuracy, brier, per_domain}
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class ModelVersion(Base):
    __tablename__ = "model_versions"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    base_model: Mapped[str] = mapped_column(String)
    adapter_path: Mapped[str] = mapped_column(Text, default="")
    params: Mapped[dict] = mapped_column(JSON, default=dict)
    eval_run_id: Mapped[str | None] = mapped_column(ForeignKey("eval_runs.id"), nullable=True)
    status: Mapped[str] = mapped_column(String, default="candidate")  # candidate|active|rolled_back
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


# ── Métacognition ───────────────────────────────────────────────────────
class SelfReport(Base):
    __tablename__ = "self_reports"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    stats: Mapped[dict] = mapped_column(JSON, default=dict)       # volumes, taux, brier
    weaknesses: Mapped[list] = mapped_column(JSON, default=list)  # auto-diagnostic
    plan: Mapped[list] = mapped_column(JSON, default=list)        # objectifs proposés
    brier: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


# ── Dialogue ────────────────────────────────────────────────────────────
class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Message(Base):
    __tablename__ = "messages"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"))
    role: Mapped[str] = mapped_column(String)  # user|assistant
    content: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)  # feedback → calibration
    sources: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
