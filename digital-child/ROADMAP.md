# Digital Child — Roadmap V1 → V5

| Version | Nom | Objectif | Critère GO |
|---|---|---|---|
| V1 | **L'Éveil** | Boucle complète : ingestion → RAG → curiosité → étude → Forge → QLoRA manuel | 1 cycle autonome/heure, ≥ 500 exemples filtrés |
| V2 | **Le Sommeil** | Consolidation nocturne, saillance, oubli intelligent, compression mémoire | Rétention 30 j, index sous contrôle |
| V3 | **Le Collège** | Multi-professeurs, débats, graphe de croyances complet, réputation des sources | Brier < 0,15, désaccords → fiches |
| V4 | **La Croissance** | Entraînement continu auto, registre de modèles, canary/rollback, multi-LoRA | 4 semaines de nuits sans régression |
| V5 | **L'Autonomie** | Marché cognitif, auto-amélioration A/B, curriculum, terrains de jeu | 30 j d'amélioration auto-dirigée |

## V1 — L'Éveil (ce dépôt)

Livré : tout le contenu de `backend/`, `training/`, `frontend/`, `infra/`.

KPIs : cycles/jour, exemples admis/générés (taux de la Forge), confiance moyenne déclarée vs constatée, lacunes ouvertes/fermées.

## V2 — Le Sommeil (`docs/versions/V2_memoire_consolidation.md`)

Nouveaux fichiers : `services/consolidation.py`, tâche `nightly_sleep`, colonnes de saillance actives, politique d'oubli. La connaissance très utilisée migre de Qdrant vers le dataset (→ poids), les doublons fusionnent, la saillance décroît.

## V3 — Le Collège (`docs/versions/V3_debat_multiprofesseurs.md`)

Nouveaux fichiers : `agents/debate.py` (protocole complet), `services/trust.py` (réputation calibrée des sources/professeurs), montée en gamme du graphe de croyances (fusion bayésienne, demi-vie). Le désaccord inter-professeurs devient le principal moteur de curiosité.

## V4 — La Croissance (`docs/versions/V4_entrainement_continu.md`)

Nouveaux fichiers : `services/model_registry.py`, tâche `auto_train`, mélange anti-oubli (rehearsal), éval canary automatique, rollback, routage multi-adaptateurs par domaine.

## V5 — L'Autonomie (`docs/versions/V5_auto_amelioration.md`)

Nouveaux fichiers : `services/self_improvement.py` (A/B de prompts et d'hyperparamètres sur suite gelée), `services/curriculum.py` (stades développementaux), `services/playground.py` (terrains de jeu : exercices de code exécutés, jeux textuels). Gate humain obligatoire sur toute modification structurelle.
