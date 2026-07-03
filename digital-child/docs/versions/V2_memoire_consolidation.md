# V2 — « Le Sommeil » : consolidation mémoire

**Objectif** : l'enfant ne se contente plus d'accumuler — il digère. Chaque nuit : replay des épisodes saillants, compression, migration mémoire→dataset, oubli intelligent.

**Nouveaux fichiers** : `backend/app/services/consolidation.py`, tâche `nightly_sleep` dans `tasks.py`, entrée beat `crontab(hour=2)`.

**Critère GO** : après 30 jours, l'index Qdrant croît sous-linéairement ; les fiches très utilisées sont dans le dataset.

## `backend/app/services/consolidation.py`

```python
"""Le sommeil : replay → compression → distillation → oubli.

Analogique de la consolidation hippocampo-corticale : ce qui est souvent
récupéré (RAG) mérite d'être cristallisé dans les poids ; ce qui ne sert
jamais s'estompe.
"""
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import vector
from app.db.models import Episode, TrainingExample
from app.prompts import system as P
from app.services import llm, dataset_builder

SALIENCE_DECAY = 0.97          # par nuit
CONSOLIDATION_THRESHOLD = 0.65 # saillance minimale pour le replay
FORGET_THRESHOLD = 0.12        # en dessous → archivage froid
RETRIEVAL_BONUS = 0.05         # chaque récupération RAG renforce l'épisode


def sleep_cycle(db: Session) -> dict:
    stats = {"replayed": 0, "distilled": 0, "forgotten": 0, "merged": 0}

    # 1. REPLAY : les épisodes saillants non consolidés sont résumés ensemble
    #    par thème → méta-fiches (abstraction : "qu'ai-je appris cette semaine
    #    sur X ?") → nouvelles entrées sémantiques.
    candidates = db.scalars(select(Episode)
        .where(Episode.salience >= CONSOLIDATION_THRESHOLD,
               Episode.consolidated.is_(False))
        .order_by(Episode.salience.desc()).limit(12)).all()

    groups = _cluster_by_topic(candidates)          # embeddings + seuil cos
    for group in groups:
        merged = llm.teacher(0).chat([
            {"role": "system", "content": P.SYNTHESIZER},
            {"role": "user", "content": "Fusionne ces apprentissages liés en "
             "une seule fiche plus abstraite:\n\n" +
             "\n---\n".join(e.synthesis for e in group)},
        ])
        # → ingest_text(fiche fusionnée), claims → belief_graph
        stats["merged"] += 1

    # 2. DISTILLATION : épisodes souvent récupérés → exemples d'entraînement
    #    (la connaissance migre de la mémoire externe vers les poids)
    for ep in candidates:
        forge = dataset_builder.forge(db, ep.synthesis, ep.id, "consolidation")
        ep.consolidated = True
        stats["distilled"] += forge["accepted"]
        stats["replayed"] += 1

    # 3. OUBLI : décroissance de saillance ; sous le seuil → payload archivé,
    #    point supprimé de episodic_memory (la trace SQL reste : oubli ≠ effacement)
    old = db.scalars(select(Episode).where(
        Episode.created_at < datetime.utcnow() - timedelta(days=7))).all()
    for ep in old:
        ep.salience = round(ep.salience * SALIENCE_DECAY, 3)
        if ep.salience < FORGET_THRESHOLD:
            vector.client().delete("episodic_memory", points_selector=[ep.id])
            stats["forgotten"] += 1

    return stats


def _cluster_by_topic(episodes, sim=0.78):
    """Regroupe les épisodes par similarité d'embeddings de leurs synthèses."""
    from app.services.embeddings import embed, cosine
    if not episodes:
        return []
    vecs = embed([e.synthesis[:2000] for e in episodes])
    groups, used = [], set()
    for i, e in enumerate(episodes):
        if i in used:
            continue
        group = [e]; used.add(i)
        for j in range(i + 1, len(episodes)):
            if j not in used and cosine(vecs[i], vecs[j]) > sim:
                group.append(episodes[j]); used.add(j)
        if len(group) > 1:
            groups.append(group)
    return groups
```

## Modifications

- `rag.py` : chaque hit épisodique appelle `salience += RETRIEVAL_BONUS` (ce qui sert se renforce).
- `memory.py` : `novelty` réelle = 1 − similarité max aux 5 épisodes voisins.
- `celery_app.py` :

```python
app.conf.beat_schedule["nightly-sleep"] = {
    "task": "app.workers.tasks.nightly_sleep",
    "schedule": crontab(minute=0, hour=2),
}
```
