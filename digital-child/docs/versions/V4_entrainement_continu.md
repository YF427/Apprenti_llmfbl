# V4 — « La Croissance » : entraînement continu automatique

**Objectif** : fermer la boucle poids sans humain. Quand le dataset atteint le seuil → nuit d'entraînement → éval canary → promotion ou rollback automatique. Multi-adaptateurs par domaine, routés à l'inférence.

**Nouveaux fichiers** : `backend/app/services/model_registry.py`, tâche `auto_train`, `training/router/adapter_router.py`.

**Critère GO** : 4 semaines de nuits d'entraînement consécutives sans régression d'ancrage ni intervention.

## `backend/app/services/model_registry.py`

```python
"""Registre de versions : lignée, promotion, rollback.

Invariant de sécurité : il existe toujours exactement un modèle 'active',
et la promotion exige une éval canary non régressive DANS LA MÊME transaction.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.models import EvalRun, ModelVersion

REGRESSION_TOLERANCE = 0.02

def active(db: Session) -> ModelVersion | None:
    return db.scalar(select(ModelVersion).where(ModelVersion.status == "active"))

def promote_if_better(db: Session, candidate: ModelVersion,
                      cand_eval: EvalRun, active_eval: EvalRun) -> bool:
    cand_acc = cand_eval.metrics.get("accuracy") or 0
    base_acc = active_eval.metrics.get("accuracy") or 0
    cand_brier = cand_eval.metrics.get("brier") or 1
    base_brier = active_eval.metrics.get("brier") or 1
    ok = (cand_acc >= base_acc - REGRESSION_TOLERANCE
          and cand_brier <= base_brier + REGRESSION_TOLERANCE)
    if ok:
        current = active(db)
        if current:
            current.status = "rolled_back" if cand_acc > base_acc else "candidate"
        candidate.status = "active"
        candidate.eval_run_id = cand_eval.id
    return ok
```

## Tâche `auto_train` (ajout à `tasks.py`)

```python
@app.task(name="app.workers.tasks.auto_train")
def auto_train() -> dict:
    """Nuit d'entraînement complète, déclenchée quand dataset_ready >= seuil.
    Le GPU peut être une autre machine : ce task orchestre via SSH/HTTP
    (TRAINER_URL) et attend le résultat."""
    with db_session() as db:
        n = db.scalar(select(func.count(TrainingExample.id))
                      .where(TrainingExample.status == "new")) or 0
        if n < settings.dataset_train_threshold:
            return {"skipped": True, "n": n}

    # 1. export dataset  2. lancer train_qlora sur la machine GPU
    # 3. export GGUF + ollama create digital-child:vN
    # 4. éval canary du candidat ET de l'actif (mêmes items, même juge)
    # 5. promote_if_better() → swap STUDENT_MODEL (variable runtime, pas .env)
    # 6. échec → candidat marqué rolled_back + lacune 'eval_failure' par item raté
    ...
```

## Routage multi-adaptateurs (`training/router/adapter_router.py`)

Un adaptateur LoRA par macro-domaine (ex. `code`, `sciences`, `perso`), entraînés sur des sous-ensembles du dataset étiquetés par domaine. À l'inférence, un classifieur d'embeddings choisit l'adaptateur (ou le modèle fusionné le plus proche). C'est l'amorce de la « plasticité structurale » : les cartes corticales de l'enfant.

```python
def route(question_embedding, adapters: dict[str, list[float]]) -> str:
    """adapters: nom → centroïde des embeddings de son sous-dataset."""
    from app.services.embeddings import cosine
    return max(adapters, key=lambda a: cosine(question_embedding, adapters[a]))
```

Anti-oubli renforcé : le mélange d'entraînement inclut `replay.jsonl` (V1), plus un échantillon des transcriptions de débats (V3) et des fiches consolidées (V2) — la nuit rejoue toute la vie de l'enfant, pas seulement sa journée.
