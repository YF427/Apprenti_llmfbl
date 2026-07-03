"""Session d'étude : le cœur battant de la boucle d'apprentissage.

Objectif → requêtes → sources web → leçon (professeur) → critique (autre modèle)
→ révision → synthèse (fiche + croyances) → intégration graphe → Forge → épisode.
"""
import logging

from sqlalchemy.orm import Session

from app.db.models import LearningGoal
from app.prompts import system as P
from app.services import belief_graph, dataset_builder, llm, memory, web_research
from app.services.ingestion import ingest_text

log = logging.getLogger("study")


class StudySession:
    def __init__(self, db: Session, goal: LearningGoal, budget: int = 25):
        self.db = db
        self.goal = goal
        self.calls = 0
        self.budget = budget
        self.trace: dict = {"goal": goal.question, "steps": []}

    def _spend(self, n: int = 1):
        self.calls += n
        if self.calls > self.budget:
            raise RuntimeError("Budget de cycle épuisé")

    def _step(self, name: str, **data):
        self.trace["steps"].append({"step": name, **data})
        log.info("[%s] %s", self.goal.topic[:40], name)

    def run(self) -> dict:
        student = llm.student()
        prof_a, prof_b = llm.teacher(0), llm.teacher(1)

        # 1. Planifier les requêtes (l'étudiant lui-même — c'est SON étude)
        self._spend()
        try:
            plan = student.chat_json([
                {"role": "system", "content": P.QUERY_PLANNER},
                {"role": "user", "content": self.goal.question},
            ])
            queries = plan.get("queries", [self.goal.question])[:3]
        except Exception:
            queries = [self.goal.question]
        self._step("queries", queries=queries)

        # 2. Recherche web multi-sources
        sources = web_research.gather(queries)
        self._step("web", n_sources=len(sources),
                   urls=[s["url"] for s in sources])

        # 3. Leçon du professeur, ancrée dans les sources
        self._spend()
        lesson = prof_a.chat([
            {"role": "system", "content": P.TEACHER_LESSON},
            {"role": "user", "content": f"QUESTION D'ÉTUDE : {self.goal.question}\n\n"
                                        f"SOURCES :\n{web_research.format_sources(sources)}"},
        ], max_tokens=3000)
        self._step("lesson", chars=len(lesson))

        # 4. Critique par un modèle différent, puis révision si problème majeur
        self._spend()
        try:
            review = prof_b.chat_json([
                {"role": "system", "content": P.CRITIC_REVIEW},
                {"role": "user", "content": lesson[:6000]},
            ])
        except Exception:
            review = {"severity": "none", "issues": []}
        self._step("critique", severity=review.get("severity"),
                   issues=review.get("issues", [])[:5])

        if review.get("severity") == "major":
            self._spend()
            lesson = prof_a.chat([
                {"role": "system", "content": P.TEACHER_LESSON},
                {"role": "user", "content": f"QUESTION : {self.goal.question}\n\n"
                                            f"SOURCES :\n{web_research.format_sources(sources)}\n\n"
                                            f"Ta première version a été critiquée : {review.get('issues')}\n"
                                            f"Corrige et réécris la leçon."},
            ], max_tokens=3000)
            self._step("revision")

        # 5. Synthèse : fiche + croyances + surprise
        self._spend()
        synth = prof_b.chat_json([
            {"role": "system", "content": P.SYNTHESIZER},
            {"role": "user", "content": lesson[:8000]},
        ], max_tokens=2500)
        fiche = synth.get("fiche", lesson[:1200])
        surprise = float(synth.get("surprise", 0.5))
        self._step("synthesis", n_claims=len(synth.get("claims", [])),
                   surprise=surprise)

        # 6. Intégration : graphe de croyances + concepts + mémoire sémantique
        evidence = [{"source": s["url"], "trust": s["trust"]} for s in sources[:3]]
        graph_stats = belief_graph.integrate_claims(
            self.db, synth.get("claims", []), evidence)
        for name in synth.get("concepts", [])[:8]:
            belief_graph.upsert_concept(self.db, name, studied=True)
        ingest_text(self.db, fiche, title=f"Fiche : {self.goal.topic}",
                    origin=f"study:{self.goal.id}", source_type="synthesis",
                    trust=0.75)
        self._step("integration", **graph_stats)

        # 7. Épisode (mémoire vécue)
        episode = memory.record_episode(
            self.db, kind="study", synthesis=fiche, trace=self.trace,
            surprise=surprise, usefulness=self.goal.value_score,
            goal_id=self.goal.id)

        # 8. La Forge : exercices → dataset
        forge_stats = dataset_builder.forge(self.db, fiche, episode.id,
                                            teacher_model=prof_a.model)
        self._step("forge", **forge_stats)

        return {"fiche": fiche, "graph": graph_stats, "forge": forge_stats,
                "surprise": surprise, "calls_used": self.calls,
                "episode_id": episode.id}
