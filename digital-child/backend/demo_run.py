"""Démonstration bout-en-bout du Digital Child en mode démo (LLM simulé).

Lance la VRAIE API en processus (TestClient) et déroule le scénario :
  1. santé + état initial (mémoire vide)
  2. on pose une question hors-sujet → réponse peu sûre → lacune créée
  3. on nourrit l'enfant d'un document → indexation
  4. cycle d'étude autonome → leçon → synthèse → graphe → Forge (dataset)
  5. on repose une question → il répond depuis sa mémoire
  6. métriques finales + rapport métacognitif

Usage :
  LLM_MODE=mock CELERY_EAGER=true DATABASE_URL=sqlite:///./demo.db \
  QDRANT_URL=local:./demo_qdrant python demo_run.py
"""
import os
import textwrap

os.environ.setdefault("LLM_MODE", "mock")
os.environ.setdefault("CELERY_EAGER", "true")
os.environ.setdefault("DATABASE_URL", "sqlite:///./demo.db")
os.environ.setdefault("QDRANT_URL", "local:./demo_qdrant")
os.environ.setdefault("UPLOAD_DIR", ".")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def show(title):
    print("\n" + "═" * 68 + f"\n▶ {title}\n" + "═" * 68)


def main():
    with TestClient(app) as c:
        show("1. SANTÉ & ÉTAT INITIAL")
        print("health :", c.get("/health").json())
        ov = c.get("/metrics/overview").json()
        print(f"documents={ov['documents']}  épisodes={ov['episodes']}  "
              f"concepts={ov['graph']['concepts']}  lacunes={ov['open_gaps']}")

        show("2. QUESTION HORS-SUJET → réponse peu sûre → LACUNE")
        r = c.post("/chat", json={"message": "Que sais-tu de la photosynthèse ?"}).json()
        print("Enfant :", textwrap.shorten(r["answer"], 200))
        print(f"confiance={r['confidence']}  lacune_créée={r['gap_created']}")

        show("3. INGESTION D'UN DOCUMENT")
        doc = ("La curiosité artificielle est un mécanisme qui pousse un agent à "
               "explorer ce qu'il prédit mal. Le progrès d'apprentissage — la vitesse "
               "à laquelle l'erreur de prédiction diminue — sert de récompense "
               "intrinsèque. Un agent curieux privilégie les zones ni trop faciles "
               "ni trop difficiles, à la frontière de ses compétences.") * 3
        with open("demo_doc.txt", "w", encoding="utf-8") as f:
            f.write(doc)
        with open("demo_doc.txt", "rb") as f:
            up = c.post("/documents/upload",
                        files={"file": ("curiosite.txt", f, "text/plain")}).json()
        print("upload :", up)
        print("stats graphe :", c.get("/knowledge/stats").json())

        show("4. CYCLE D'ÉTUDE AUTONOME (curiosité → recherche → leçon → Forge)")
        cyc = c.post("/curiosity/cycle").json()
        # En mode eager, .delay() exécute inline : on peut relire l'état juste après.
        gaps = c.get("/curiosity/gaps").json()
        goals = c.get("/curiosity/goals").json()
        print(f"objectifs d'étude créés : {len(goals)}")
        if goals:
            print("  dernier :", goals[0]["topic"], "→", goals[0]["status"])
        ds = c.get("/learning/dataset/stats").json()
        print("dataset (Forge) :", ds)

        show("5. NOUVELLE QUESTION — l'enfant puise dans sa mémoire")
        r2 = c.post("/chat", json={"message": "Explique la curiosité artificielle "
                                              "et le progrès d'apprentissage."}).json()
        print("Enfant :", textwrap.shorten(r2["answer"], 240))
        print(f"confiance={r2['confidence']}")

        show("6. MÉTRIQUES FINALES & MÉTACOGNITION")
        ov2 = c.get("/metrics/overview").json()
        print(f"documents={ov2['documents']}  épisodes={ov2['episodes']}  "
              f"concepts={ov2['graph']['concepts']}  croyances={ov2['graph']['claims']}  "
              f"dataset_prêt={ov2['dataset_ready']}")
        print("concepts appris :",
              [x["name"] for x in c.get("/knowledge/concepts").json()][:6])
        bel = c.get("/knowledge/beliefs").json()
        print("exemple de croyance :", bel[0] if bel else "—")
        c.post("/learning/evals/run")  # eager
        print("\n✅ Boucle complète exécutée : perception → curiosité → étude → "
              "graphe → Forge → mémoire.")


if __name__ == "__main__":
    main()
