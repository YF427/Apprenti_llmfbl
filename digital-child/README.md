# Digital Child 🧒⚡

**Un organisme d'apprentissage autonome** : un petit LLM local qui apprend en continu du Web, d'autres LLM (professeurs) et de vos documents — détecte ses lacunes, étudie, génère ses propres exercices, s'évalue, et consolide ce qu'il apprend dans ses poids via QLoRA.

Implémentation V1 de l'architecture **PAIDEIA** (voir `../DIGITAL_CHILD_RECHERCHE.md`).

## Architecture

```
frontend (Next.js) ──► api (FastAPI) ──► PostgreSQL (croyances, lacunes, dataset, évals)
                          │              Qdrant (mémoire sémantique + épisodique)
                          │              Redis (queues, mémoire de travail)
                          ▼
                    worker + beat (Celery) ── boucle d'apprentissage périodique
                          │
              ┌───────────┼─────────────┐
              ▼           ▼             ▼
         Étudiant     Professeurs     Web
        (Ollama,      (OpenRouter    (recherche +
         LLM local)    ou autres)     extraction)
                          │
                          ▼
               training/ (QLoRA via Unsloth → GGUF → Ollama)
```

## Démarrage rapide

```bash
cp .env.example .env          # renseigner OPENROUTER_API_KEY
docker compose up -d --build
docker compose --profile local-llm up -d   # option : Ollama conteneurisé
# ou utilisez un Ollama déjà installé sur l'hôte (voir .env.example)

# modèles locaux
ollama pull qwen3:4b
ollama pull nomic-embed-text
```

- Dashboard : http://localhost:3000
- API docs : http://localhost:8000/docs

### Premier apprentissage

```bash
# 1. Nourrir l'enfant avec un document
curl -F "file=@mon_doc.pdf" http://localhost:8000/documents/upload

# 2. Discuter (toute réponse peu sûre devient une lacune → future étude)
curl -X POST http://localhost:8000/chat -H 'Content-Type: application/json' \
  -d '{"message": "Explique-moi le contenu de mon document"}'

# 3. Déclencher un cycle d'étude immédiatement (sinon : automatique, cf. LOOP_MINUTES)
curl -X POST http://localhost:8000/curiosity/cycle

# 4. Quand le dataset est prêt (≥ DATASET_TRAIN_THRESHOLD exemples filtrés) :
make train        # QLoRA sur GPU (ou Google Colab, cf. training/README)
make export-gguf  # adaptateur → GGUF → `ollama create digital-child:v1`
# puis STUDENT_MODEL=digital-child:v1 dans .env → l'enfant a grandi.
```

### Mode démo (sans Docker, sans GPU, sans clé API)

Pour tester toute la plomberie avec un LLM simulé :

```bash
cd backend && pip install -r requirements.txt
LLM_MODE=mock CELERY_EAGER=true \
DATABASE_URL=sqlite:///./demo.db QDRANT_URL=local:./demo_qdrant \
uvicorn app.main:app --port 8000
```

Les mêmes endpoints fonctionnent ; les leçons/notes sont simulées (`app/services/mock_llm.py`).

## Matériel requis

| Composant | Minimum | Confortable |
|---|---|---|
| Inférence étudiant (4B, 4-bit) | CPU 16 Go RAM | GPU 6 Go VRAM |
| QLoRA 4B (Unsloth) | GPU 8 Go VRAM (ou Colab gratuit) | GPU 12–24 Go |
| Professeurs | ~5–20 €/mois d'API | — |

## Arborescence

```
digital-child/
├── docker-compose.yml, .env.example, Makefile
├── infra/postgres/init.sql
├── backend/
│   ├── requirements.txt, Dockerfile
│   └── app/
│       ├── main.py, config.py
│       ├── db/        # models.py (SQL), vector.py (Qdrant), session.py
│       ├── schemas/   # Pydantic
│       ├── api/routes/  # documents, chat, knowledge, curiosity, learning, metrics
│       ├── services/  # llm, embeddings, ingestion, rag, web_research,
│       │              # belief_graph, gap_detector, dataset_builder, memory, evaluation
│       ├── agents/    # student, teacher, critic, curiosity, metacognition, debate
│       ├── prompts/   # tous les prompts système (français)
│       └── workers/   # celery_app.py, tasks.py (la boucle d'apprentissage)
├── training/          # prepare_dataset.py, train_qlora.py, evaluate.py, configs/
├── frontend/          # dashboard Next.js + Tailwind
└── docs/versions/     # V2 → V5 : specs + code des nouveaux modules
```

## La boucle d'apprentissage (V1)

Toutes les `LOOP_MINUTES` minutes, le worker exécute `run_learning_cycle` :

1. **Choisir** la lacune la plus prioritaire (ou en inventer une par curiosité)
2. **Rechercher** : requêtes web générées → extraction → sources scorées
3. **Leçon** : un professeur rédige un cours ancré dans les sources
4. **Critique** : un second modèle relit, la leçon est révisée
5. **Synthèse** : fiche de savoir + croyances (triplets) → graphe + Qdrant
6. **Forge** : questions/réponses générées, notées, dédupliquées → dataset
7. **Épisode** mémorisé, lacune fermée, métriques mises à jour

La nuit (`SELF_REPORT_CRON`), un rapport métacognitif mesure calibration et progrès, et sème les lacunes du lendemain. Voir `ROADMAP.md` pour V2→V5.

## Sécurité & garde-fous

- Budget dur de tokens par cycle (`MAX_CYCLE_CALLS`)
- Suite d'évaluation gelée (`training/data/anchor_suite.jsonl`) — jamais entraînée
- Promotion d'un modèle uniquement si non-régression sur l'ancrage
- Provenance complète : chaque exemple d'entraînement est traçable jusqu'à ses sources
