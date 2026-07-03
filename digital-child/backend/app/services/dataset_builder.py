"""La Forge : fiche de savoir → exercices → notation → déduplication → dataset.

Règles anti-effondrement :
1. Le générateur n'est jamais le notateur (professeurs différents).
2. Rien n'entre sous QUALITY_THRESHOLD.
3. Déduplication par embeddings (DEDUP_SIM_THRESHOLD).
4. Toute paire est traçable à son épisode → ses sources.
"""
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import TrainingExample
from app.prompts import system as P
from app.services import llm
from app.services.embeddings import cosine, embed

SYSTEM_STUDENT = ("Tu es Digital Child, une IA qui apprend en continu. "
                  "Réponds avec exactitude et honnêteté.")


def generate_pairs(fiche: str, n: int | None = None) -> list[dict]:
    n = n or settings.qa_per_session
    gen = llm.teacher(0)
    try:
        data = gen.chat_json([
            {"role": "system", "content": P.QA_GENERATOR},
            {"role": "user", "content": f"Fiche de savoir:\n{fiche}\n\nGénère {n} paires."},
        ], max_tokens=3000)
        return data.get("pairs", [])[:n]
    except Exception:
        return []


def score_pair(fiche: str, pair: dict) -> dict:
    critic = llm.teacher(1)  # modèle différent du générateur
    try:
        return critic.chat_json([
            {"role": "system", "content": P.QA_CRITIC},
            {"role": "user", "content": f"Fiche source:\n{fiche[:4000]}\n\n"
                                        f"Question: {pair['question']}\n"
                                        f"Réponse: {pair['answer']}"},
        ])
    except Exception:
        return {"overall": 0, "verdict": "reject", "reason": "scoring failed"}


def is_duplicate(db: Session, question: str) -> bool:
    recent = db.scalars(select(TrainingExample)
                        .order_by(TrainingExample.created_at.desc())
                        .limit(300)).all()
    if not recent:
        return False
    existing_qs = [ex.messages[-2]["content"] for ex in recent
                   if isinstance(ex.messages, list) and len(ex.messages) >= 2]
    if not existing_qs:
        return False
    vecs = embed([question] + existing_qs[:100])
    return any(cosine(vecs[0], v) > settings.dedup_sim_threshold for v in vecs[1:])


def forge(db: Session, fiche: str, episode_id: str | None,
          teacher_model: str) -> dict:
    """Pipeline complet. Retourne {generated, accepted, rejected}."""
    pairs = generate_pairs(fiche)
    accepted = rejected = 0
    for pair in pairs:
        if not pair.get("question") or not pair.get("answer"):
            continue
        if is_duplicate(db, pair["question"]):
            rejected += 1
            continue
        scores = score_pair(fiche, pair)
        overall = float(scores.get("overall", 0))
        example = TrainingExample(
            messages=[
                {"role": "system", "content": SYSTEM_STUDENT},
                {"role": "user", "content": pair["question"]},
                {"role": "assistant", "content": pair["answer"]},
            ],
            source="teacher", teacher_model=teacher_model, episode_id=episode_id,
            scores=scores, quality=overall,
            split="val" if accepted % 10 == 9 else "train",
            status="new" if (scores.get("verdict") == "accept"
                             and overall >= settings.quality_threshold) else "rejected",
        )
        db.add(example)
        if example.status == "new":
            accepted += 1
        else:
            rejected += 1
    return {"generated": len(pairs), "accepted": accepted, "rejected": rejected}


def export_jsonl(db: Session, path: str, split: str = "train") -> int:
    examples = db.scalars(select(TrainingExample).where(
        TrainingExample.status == "new", TrainingExample.split == split)).all()
    with open(path, "w", encoding="utf-8") as f:
        for ex in examples:
            f.write(json.dumps({"messages": ex.messages}, ensure_ascii=False) + "\n")
    for ex in examples:
        ex.status = "exported"
    return len(examples)
