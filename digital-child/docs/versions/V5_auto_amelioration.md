# V5 — « L'Autonomie » : auto-amélioration, curriculum, terrains de jeu

**Objectif** : l'enfant améliore ses propres stratégies d'apprentissage — méthode scientifique appliquée à soi. Curriculum par stades développementaux. Terrains de jeu où la vérité ne vient pas d'un professeur mais de l'EXÉCUTION (code testé, jeux) : le seul moyen de dépasser ses professeurs.

**Nouveaux fichiers** : `services/self_improvement.py`, `services/curriculum.py`, `services/playground.py`.

**Critère GO** : 30 jours seul → amélioration mesurable sur suite gelée + au moins 2 stratégies auto-découvertes adoptées.

## `backend/app/services/self_improvement.py`

```python
"""A/B scientifique sur soi-même.

Le rapport métacognitif émet des hypothèses ("mon seuil de dédup rejette de
bons exemples"). Chacune devient une EXPÉRIENCE : variante vs contrôle,
métrique pré-déclarée, suite gelée. Jamais de modification sans A/B gagné.
Le registre des expériences (gagnées ET perdues) est lui-même une mémoire :
l'enfant apprend comment il apprend.
"""
MUTABLE = {
    "prompts":       ["QA_GENERATOR", "TEACHER_LESSON", "CURIOSITY_GOALS"],
    "hyperparams":   ["quality_threshold", "dedup_sim_threshold",
                      "qa_per_session", "low_confidence_threshold"],
    "curriculum":    ["stage_gates", "domain_weights"],
    # "architecture" : PROPOSITIONS UNIQUEMENT → revue humaine obligatoire
}

def run_experiment(db, hypothesis: dict) -> dict:
    """hypothesis = {"target": "hyperparams.quality_threshold",
                     "variant": 6.5, "metric": "forge_accept_rate",
                     "expected": "+10%"}"""
    control = snapshot_current_config()
    baseline = measure(db, metric=hypothesis["metric"], config=control, n=30)
    variant_score = measure(db, metric=hypothesis["metric"],
                            config=apply_variant(control, hypothesis), n=30)
    win = variant_score > baseline * 1.03   # marge anti-bruit
    record_experiment(db, hypothesis, baseline, variant_score, win)
    if win and hypothesis["target"].split(".")[0] in MUTABLE:
        commit_variant(hypothesis)          # persisté en DB, pas en .env
    return {"win": win, "baseline": baseline, "variant": variant_score}
```

## `backend/app/services/curriculum.py`

```python
"""Stades développementaux : les capacités se débloquent quand les
fondations sont mesurées solides (Piaget, opérationnalisé)."""
STAGES = [
    {"name": "sensorimoteur",  # V1 : percevoir, mémoriser, répondre
     "unlocked": lambda m: True},
    {"name": "préopératoire",  # relier : graphe dense, analogies
     "unlocked": lambda m: m["claims"] > 500 and m["accuracy"] > 0.5},
    {"name": "opératoire",     # raisonner : débats, multi-étapes, code
     "unlocked": lambda m: m["brier"] < 0.2 and m["accuracy"] > 0.65},
    {"name": "formel",         # abstraire : théories, contre-exemples, A/B sur soi
     "unlocked": lambda m: m["accuracy"] > 0.75 and m["experiments_won"] >= 2},
]

def current_stage(metrics: dict) -> str:
    stage = STAGES[0]["name"]
    for s in STAGES:
        if s["unlocked"](metrics):
            stage = s["name"]
    return stage
```

Chaque stade module la boucle : au stade sensorimoteur la curiosité privilégie les stubs et documents utilisateur ; au stade formel elle finance débats, falsification de théories et expériences sur soi.

## `backend/app/services/playground.py`

```python
"""Terrains de jeu : apprendre du MONDE, pas seulement des professeurs.

La vérité d'exécution est le seul signal qui permette de dépasser ses
professeurs (limite théorique n°1 du document de recherche).
"""

def code_playground(db, topic: str) -> dict:
    """1. L'enfant génère un problème de code + tests (depuis une fiche).
    2. Il tente une solution SANS professeur.
    3. Les tests s'exécutent en sandbox (docker, réseau coupé, timeout).
    4. Échec → il étudie l'erreur (traceback = leçon gratuite et parfaite).
    5. Réussite après échec = exemple d'entraînement premium
       (question + solution VÉRIFIÉE, quality=10, source='playground')."""

def text_game_playground(db) -> dict:
    """Jeux à règles vérifiables (grilles logiques, 20 questions, énigmes
    à solution unique) générés par un professeur, joués par l'enfant.
    La victoire/défaite est objective → intuition causale + planification."""
```

## Garde-fous V5 (non négociables)

Budget d'expériences plafonné (10 % du budget total) ; suite gelée inviolable (hash vérifié) ; toute proposition architecturale → fichier `proposals/` + revue humaine ; kill-switch : `POST /governor/pause` arrête toute boucle en une requête ; journal d'expériences immuable (append-only).
