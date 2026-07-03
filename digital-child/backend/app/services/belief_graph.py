"""Graphe de croyances : le world model textuel.

Chaque croyance = (sujet, relation, objet) + confiance + provenance + demi-vie.
Les contradictions ne sont pas des erreurs : elles deviennent des lacunes
('tension épistémique' → curiosité). Les concepts cités mais jamais étudiés
deviennent des 'stubs' → futurs sujets d'étude.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Claim, Concept, KnowledgeGap


def _norm(s: str) -> str:
    return " ".join(s.lower().split())


def upsert_concept(db: Session, name: str, summary: str = "",
                   studied: bool = False) -> Concept:
    concept = db.scalar(select(Concept).where(Concept.name == _norm(name)))
    if concept is None:
        concept = Concept(name=_norm(name), summary=summary, is_stub=not studied)
        db.add(concept)
        db.flush()
        if not studied:
            db.add(KnowledgeGap(
                kind="stub_concept",
                description=f"Concept mentionné mais jamais étudié : {name}",
                context={"concept": name}, priority=0.35,
            ))
    else:
        if studied:
            concept.is_stub = False
            concept.confidence = min(1.0, concept.confidence + 0.15)
        if summary and len(summary) > len(concept.summary or ""):
            concept.summary = summary
    return concept


def integrate_claims(db: Session, claims: list[dict], evidence: list[dict]) -> dict:
    """Fusionne des claims extraits d'une synthèse. Retourne stats + contradictions."""
    added, reinforced, contradictions = 0, 0, 0
    for c in claims:
        subj, pred, obj = _norm(c.get("subject", "")), _norm(c.get("predicate", "")), c.get("object", "").strip()
        if not (subj and pred and obj):
            continue
        conf = float(c.get("confidence", 0.6))
        half_life = 60.0 if c.get("perishable") else 365.0 * 4

        existing = db.scalars(select(Claim).where(
            Claim.subject == subj, Claim.predicate == pred,
            Claim.status != "retired")).all()

        same = next((e for e in existing if _norm(e.object) == _norm(obj)), None)
        if same is not None:
            # confirmation indépendante → renforcement (noisy-OR)
            same.confidence = round(1 - (1 - same.confidence) * (1 - conf * 0.5), 3)
            same.evidence = (same.evidence or []) + evidence
            reinforced += 1
            continue

        conflicting = [e for e in existing if _norm(e.object) != _norm(obj)]
        claim = Claim(subject=subj, predicate=pred, object=obj, confidence=conf,
                      evidence=evidence, half_life_days=half_life)
        db.add(claim)
        added += 1

        if conflicting:
            claim.status = "contested"
            for e in conflicting:
                e.status = "contested"
            contradictions += 1
            db.add(KnowledgeGap(
                kind="contradiction",
                description=f"Croyances contradictoires : '{subj} {pred}' → "
                            f"'{obj}' vs '{conflicting[0].object}'",
                context={"subject": subj, "predicate": pred,
                         "objects": [obj] + [e.object for e in conflicting]},
                priority=0.8,  # les tensions sont prioritaires
            ))

        upsert_concept(db, subj)

    return {"added": added, "reinforced": reinforced,
            "contradictions": contradictions}


def stats(db: Session) -> dict:
    from sqlalchemy import func
    total = db.scalar(select(func.count(Claim.id))) or 0
    contested = db.scalar(select(func.count(Claim.id)).where(Claim.status == "contested")) or 0
    concepts = db.scalar(select(func.count(Concept.id))) or 0
    stubs = db.scalar(select(func.count(Concept.id)).where(Concept.is_stub)) or 0
    return {"claims": total, "contested": contested,
            "concepts": concepts, "stub_concepts": stubs}
