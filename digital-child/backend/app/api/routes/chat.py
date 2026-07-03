from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.models import Conversation, Message
from app.db.session import get_db
from app.schemas.core import ChatRequest, ChatResponse, FeedbackRequest
from app.services import rag

router = APIRouter(prefix="/chat", tags=["dialogue"])


@router.post("", response_model=ChatResponse)
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    """Dialogue avec l'enfant. Toute réponse peu sûre devient une lacune à étudier."""
    conv = db.get(Conversation, req.conversation_id) if req.conversation_id else None
    if conv is None:
        conv = Conversation()
        db.add(conv)
        db.flush()

    db.add(Message(conversation_id=conv.id, role="user", content=req.message))
    result = rag.answer(db, req.message)
    db.add(Message(conversation_id=conv.id, role="assistant",
                   content=result["answer"], confidence=result["confidence"],
                   sources=result["sources"]))
    db.commit()
    return ChatResponse(conversation_id=conv.id, **result)


@router.post("/feedback")
def feedback(req: FeedbackRequest, db: Session = Depends(get_db)):
    """Feedback humain correct/incorrect → calibration (Brier) + lacune si erreur."""
    msg = db.get(Message, req.message_id)
    if msg is None:
        raise HTTPException(404, "message inconnu")
    msg.correct = req.correct
    if not req.correct:
        from app.db.models import KnowledgeGap
        db.add(KnowledgeGap(kind="user_flag",
                            description=f"Réponse signalée fausse : {msg.content[:300]}",
                            context={"message_id": msg.id}, priority=0.85))
    db.commit()
    return {"ok": True, "gap_created": not req.correct}
