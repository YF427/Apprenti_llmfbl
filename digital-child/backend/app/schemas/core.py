"""Schémas Pydantic de l'API."""
from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    use_rag: bool = True


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str
    confidence: float
    sources: list[dict] = []
    gap_created: bool = False


class UrlIngestRequest(BaseModel):
    url: str
    trust: float | None = None


class GapOut(BaseModel):
    id: str
    kind: str
    description: str
    priority: float
    status: str

    class Config:
        from_attributes = True


class GoalOut(BaseModel):
    id: str
    topic: str
    question: str
    status: str
    value_score: float

    class Config:
        from_attributes = True


class FeedbackRequest(BaseModel):
    message_id: str
    correct: bool
