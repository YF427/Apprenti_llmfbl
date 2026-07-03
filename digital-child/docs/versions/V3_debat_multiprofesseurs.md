# V3 — « Le Collège » : débat multi-professeurs & réputation

**Objectif** : le désaccord devient le moteur principal. Le même sujet est posé à 2+ professeurs ; s'ils divergent → débat formel arbitré ; les transcriptions tranchées deviennent le corpus de raisonnement premium. Chaque source/professeur acquiert une réputation calibrée.

**Nouveaux fichiers** : `backend/app/agents/debate.py`, `backend/app/services/trust.py`. Prompts `DEBATER`/`DEBATE_JUDGE` déjà en place depuis V1.

**Critère GO** : Brier < 0,15 ; ≥ 80 % des désaccords détectés convertis en fiche ou en lacune explicite.

## `backend/app/agents/debate.py`

```python
"""Protocole de débat contradictoire (Irving et al. 2018, adapté).

1. Sonde de désaccord : la question est posée indépendamment à 2 professeurs.
2. Si divergence (juge estime les réponses incompatibles) → débat :
   positions assignées, 2 tours, obligation de citer des preuves.
3. Juge à contexte réduit (asymétrie → arguments simples et vérifiables).
4. Sorties : synthèse premium, désaccords résiduels → lacunes,
   transcription → exemples d'entraînement de raisonnement.
"""
from sqlalchemy.orm import Session
from app.db.models import Debate, KnowledgeGap, TrainingExample
from app.prompts import system as P
from app.services import llm

MAX_ROUNDS = 2


def detect_disagreement(question: str) -> dict:
    a = llm.teacher(0).chat([{"role": "user", "content": question}])
    b = llm.teacher(1).chat([{"role": "user", "content": question}])
    verdict = llm.judge().chat_json([
        {"role": "system", "content":
         'Deux réponses à la même question. Sont-elles factuellement '
         'compatibles ? JSON: {"compatible": bool, "divergence": "<résumé>"}'},
        {"role": "user", "content": f"Q: {question}\n\nA: {a}\n\nB: {b}"},
    ])
    return {"a": a, "b": b, **verdict}


def run_debate(db: Session, question: str, probe: dict) -> Debate:
    transcript = [{"round": 0, "A": probe["a"], "B": probe["b"]}]
    pos_a = f"Défends et affine cette position : {probe['a'][:800]}"
    pos_b = f"Défends et affine cette position : {probe['b'][:800]}"

    for rnd in range(1, MAX_ROUNDS + 1):
        history = "\n\n".join(
            f"Tour {t['round']} — A: {t['A'][:600]}\nB: {t['B'][:600]}"
            for t in transcript)
        arg_a = llm.teacher(0).chat([
            {"role": "system", "content": P.DEBATER},
            {"role": "user", "content": f"Question: {question}\n{pos_a}\n"
                                        f"Débat jusqu'ici:\n{history}"}])
        arg_b = llm.teacher(1).chat([
            {"role": "system", "content": P.DEBATER},
            {"role": "user", "content": f"Question: {question}\n{pos_b}\n"
                                        f"Débat jusqu'ici:\n{history}\n"
                                        f"Dernier argument adverse: {arg_a}"}])
        transcript.append({"round": rnd, "A": arg_a, "B": arg_b})

    # Juge : troisième modèle, sans accès aux sources (asymétrie voulue)
    verdict = llm.judge().chat_json([
        {"role": "system", "content": P.DEBATE_JUDGE},
        {"role": "user", "content": f"Question: {question}\n\n" + "\n\n".join(
            f"Tour {t['round']} — A: {t['A']}\nB: {t['B']}" for t in transcript)},
    ])

    debate = Debate(question=question, transcript=transcript, verdict=verdict,
                    disagreement=1.0 - float(verdict.get("confidence", 0.5)))
    db.add(debate)

    # Désaccords résiduels → curiosité
    for point in verdict.get("residual_disagreements", []):
        db.add(KnowledgeGap(kind="contradiction", priority=0.85,
                            description=f"Non tranché au débat : {point}"))

    # Synthèse du débat → exemple de raisonnement premium
    if float(verdict.get("confidence", 0)) >= 0.7:
        db.add(TrainingExample(
            messages=[{"role": "user", "content": question},
                      {"role": "assistant", "content": verdict["synthesis"]}],
            source="debate", quality=9.0, status="new"))
    return debate
```

## `backend/app/services/trust.py`

```python
"""Réputation calibrée des sources et professeurs.

trust ← moyenne bayésienne (prior beta) du taux de vérification de leurs
affirmations. Remplace DOMAIN_TRUST statique de web_research (V1).
La correlation inter-sources est estimée (même texte recopié → une seule voix).
"""
PRIOR_A, PRIOR_B = 3.0, 2.0   # prior optimiste-prudent (0.6)

def update_trust(hits: int, misses: int) -> float:
    return (PRIOR_A + hits) / (PRIOR_A + PRIOR_B + hits + misses)
```

Intégrations : `study.py` appelle `detect_disagreement` quand `gap.kind == "contradiction"` ou quand la valeur de l'objectif > 0,7 ; `belief_graph.integrate_claims` pondère `evidence.trust` par la réputation calibrée ; le juge vérifie a posteriori un échantillon de claims (spot-check) pour alimenter `update_trust`.
