"""RAG : la mémoire externe de l'enfant (hippocampe).

Répond avec provenance + sonde de confiance. Toute réponse sous le seuil de
confiance crée une lacune → la conversation nourrit la curiosité.
"""
from sqlalchemy.orm import Session

from app.config import settings
from app.db import vector
from app.db.models import KnowledgeGap
from app.prompts import system as P
from app.services import llm
from app.services.embeddings import embed_one


def retrieve(query: str, k: int = 5) -> list[dict]:
    vec = embed_one(query)
    sem = vector.search("semantic_chunks", vec, limit=k)
    epi = vector.search("episodic_memory", vec, limit=2)
    return sem + epi


def answer(db: Session, question: str) -> dict:
    contexts = retrieve(question)
    ctx_text = "\n\n".join(
        f"[{i+1}] ({c.get('title', c.get('kind', 'souvenir'))}) {c.get('text', '')[:1500]}"
        for i, c in enumerate(contexts)
    ) or "(mémoire vide sur ce sujet)"

    student = llm.student()
    raw = student.chat([
        {"role": "system", "content": P.STUDENT_CHAT},
        {"role": "user", "content": f"CONTEXTE:\n{ctx_text}\n\nQUESTION: {question}"},
    ])

    # Sonde de confiance (métacognition niveau 1)
    confidence = 0.5
    try:
        probe = student.chat_json([
            {"role": "system", "content": P.CONFIDENCE_PROBE},
            {"role": "user", "content": f"Question: {question}\nTa réponse: {raw[:2000]}"},
        ])
        confidence = float(probe.get("confidence", 0.5))
    except Exception:
        pass

    gap_created = False
    if confidence < settings.low_confidence_threshold:
        db.add(KnowledgeGap(
            kind="low_confidence",
            description=f"Réponse incertaine (conf={confidence:.2f}) à : {question}",
            context={"question": question, "answer_preview": raw[:500]},
            priority=round(0.5 + (settings.low_confidence_threshold - confidence), 2),
        ))
        gap_created = True

    sources = [{"title": c.get("title", ""), "score": round(c.get("score", 0), 3)}
               for c in contexts[:5]]
    return {"answer": raw, "confidence": confidence,
            "sources": sources, "gap_created": gap_created}
