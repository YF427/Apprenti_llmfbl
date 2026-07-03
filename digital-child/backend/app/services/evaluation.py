"""Le Dojo, volet mesure : suite d'ancrage gelée + notation par juge.

La suite d'ancrage (training/data/anchor_suite.jsonl) n'est JAMAIS entraînée.
Elle mesure : (a) le progrès réel, (b) l'absence de régression après QLoRA.
"""
import json
import os

from sqlalchemy.orm import Session

from app.db.models import EvalRun
from app.prompts import system as P
from app.services import llm

ANCHOR_PATH = os.environ.get("ANCHOR_SUITE", "/code/training_data/anchor_suite.jsonl")


def load_suite(path: str = ANCHOR_PATH) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def run_anchor_eval(db: Session, max_items: int = 30) -> EvalRun:
    suite = load_suite()[:max_items]
    student, judge = llm.student(), llm.judge()
    correct, total, briers = 0, 0, []

    for item in suite:
        try:
            answer = student.chat([
                {"role": "system", "content": "Réponds avec exactitude et concision."},
                {"role": "user", "content": item["question"]},
            ], temperature=0.2)
            probe = student.chat_json([
                {"role": "system", "content": P.CONFIDENCE_PROBE},
                {"role": "user", "content": f"Question: {item['question']}\nTa réponse: {answer[:1500]}"},
            ])
            conf = float(probe.get("confidence", 0.5))
            grade = judge.chat_json([
                {"role": "system", "content": P.JUDGE_EVAL},
                {"role": "user", "content": f"Question: {item['question']}\n"
                                            f"Référence: {item['answer']}\n"
                                            f"Élève: {answer}"},
            ])
            ok = bool(grade.get("correct", False))
            correct += int(ok)
            briers.append((conf - (1.0 if ok else 0.0)) ** 2)
            total += 1
        except Exception:
            continue

    metrics = {
        "n": total,
        "accuracy": round(correct / total, 3) if total else None,
        "brier": round(sum(briers) / len(briers), 3) if briers else None,
    }
    run = EvalRun(suite="anchor", model_ref=llm.student().model, metrics=metrics)
    db.add(run)
    return run
