"""LLM simulé pour le mode démo (LLM_MODE=mock).

Permet de tester TOUTE la plomberie (API, boucle, Forge, graphe, mémoire)
sans GPU, sans Ollama, sans clé API. Les réponses sont déterministes et
routées d'après le prompt système. Ce n'est PAS de l'intelligence — c'est
un banc d'essai.
"""
import hashlib
import json
import re
import time


def _h(text: str) -> float:
    """Hash → [0,1) déterministe."""
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def _topic_from(user: str) -> str:
    m = re.search(r"(?:QUESTION(?: D'ÉTUDE)?|Sujet|Lacune[^:]*)\s*:\s*(.+)", user)
    topic = (m.group(1) if m else user).strip().split("\n")[0]
    return topic[:120] or "le sujet étudié"


class MockLLM:
    def __init__(self, model: str = "mock-teacher"):
        self.model = model

    def chat(self, messages: list[dict], **kw) -> str:
        system = next((m["content"] for m in messages if m["role"] == "system"), "")
        user = next((m["content"] for m in reversed(messages)
                     if m["role"] == "user"), "")
        t = _topic_from(user)

        if "requêtes de recherche" in system:
            return json.dumps({"queries": [t, f"{t} définition", f"{t} exemples"]},
                              ensure_ascii=False)

        if "probabilité qu'elle soit factuellement correcte" in system:
            low = ("pas sûr" in user.lower() or "incertain" in user.lower()
                   or "je ne sais pas" in user.lower())
            conf = 0.38 if low else round(0.62 + 0.25 * _h(user), 2)
            return json.dumps({"confidence": conf,
                               "doubt": "peu d'éléments en mémoire" if low else ""})

        if "professeur expert" in system:
            return (f"# Leçon : {t}\n\nIdée principale : {t} repose sur des principes "
                    f"que l'on peut décomposer et vérifier. [S1]\n\nExplication : en mode "
                    f"démo, cette leçon est générée par un professeur simulé ; en mode "
                    f"live, elle serait ancrée dans les sources web fournies et rédigée "
                    f"par un vrai LLM professeur. [S1]\n\nExemple : un système qui étudie "
                    f"« {t} » formule des questions, croise des sources et en tire des "
                    f"croyances datées et sourcées. [S2]\n\nLimites : leçon simulée, "
                    f"à confiance volontairement modérée.")

        if "relecteur scientifique" in system:
            return json.dumps({"issues": [], "severity": "none", "suggestions": []})

        if "savoir structuré et mémorisable" in system:
            slug = re.sub(r"[^a-zA-Zà-ÿ0-9 ]", "", t)[:60].strip() or "sujet demo"
            return json.dumps({
                "fiche": f"Fiche ({time.strftime('%H:%M:%S')}) — {t} : concept étudié "
                         f"en mode démo. Points clés : décomposable en sous-notions, "
                         f"vérifiable par sources croisées, relié aux concepts voisins "
                         f"du graphe. Cette fiche prouve le trajet leçon→synthèse→"
                         f"graphe→Forge de la boucle d'apprentissage.",
                "concepts": [slug.lower(), "apprentissage continu"],
                "claims": [
                    {"subject": slug.lower(), "predicate": "est étudié par",
                     "object": "digital child (mode démo)", "confidence": 0.7,
                     "perishable": True},
                    {"subject": slug.lower(), "predicate": "se décompose en",
                     "object": "sous-notions vérifiables", "confidence": 0.6,
                     "perishable": False},
                ],
                "surprise": round(0.4 + 0.4 * _h(t), 2),
            }, ensure_ascii=False)

        if "créateur d'exercices" in system:
            stamp = time.strftime("%H:%M:%S")
            return json.dumps({"pairs": [
                {"question": f"Explique en une phrase : {t} ({stamp})",
                 "answer": "C'est un concept décomposable en sous-notions vérifiables, "
                           "étudié via des sources croisées.", "type": "explicative"},
                {"question": f"Quel est le piège classique quand on étudie {t} ? ({stamp})",
                 "answer": "Se fier à une source unique sans vérifier la cohérence "
                           "avec d'autres sources indépendantes.", "type": "cas limite"},
                {"question": f"Donne un contre-exemple lié à {t} ({stamp})",
                 "answer": "Un fait périssable (prix, version) mémorisé sans date "
                           "devient faux silencieusement.", "type": "contre-exemple"},
            ]}, ensure_ascii=False)

        if "notes un exercice" in system:
            score = round(7 + 2.5 * _h(user), 1)
            return json.dumps({"accuracy": score, "grounding": score, "clarity": 8,
                               "difficulty": 5, "overall": score,
                               "verdict": "accept" if score >= 7 else "reject",
                               "reason": ""})

        if "module de curiosité" in system:
            return json.dumps({"topic": "les biais des sources d'information",
                               "question": "Comment détecter qu'une source web est "
                                           "peu fiable ?",
                               "why": "adjacent aux concepts récents, utile à toute "
                                      "étude future", "value": 0.62}, ensure_ascii=False)

        if "objectif d'étude actionnable" in system:
            return json.dumps({"topic": t[:80],
                               "question": f"Que faut-il comprendre sur : {t} ?",
                               "plan_steps": ["rechercher", "croiser les sources",
                                              "synthétiser", "s'exercer"]},
                              ensure_ascii=False)

        if "module métacognitif" in system:
            return json.dumps({"strengths": ["boucle d'étude régulière"],
                               "weaknesses": ["peu de feedback humain gradé"],
                               "biases": ["surconfiance possible en mode démo"],
                               "plan": [{"action": "demander plus de feedback humain",
                                         "expected_gain": "meilleure calibration"}]},
                              ensure_ascii=False)

        if "correcteur d'examen" in system:
            ok = _h(user) > 0.35
            return json.dumps({"correct": ok, "score": 8 if ok else 3,
                               "comment": "démo"})

        # Défaut : le chat de l'étudiant (CONTEXTE + QUESTION)
        ctx_m = re.search(r"CONTEXTE:\n(.*?)\n\nQUESTION: (.*)", user, re.DOTALL)
        if ctx_m:
            ctx, q = ctx_m.group(1), ctx_m.group(2)
            words = [w for w in re.findall(r"\w{6,}", q.lower())]
            if "mémoire vide" in ctx or not any(w in ctx.lower() for w in words):
                return (f"Je ne suis pas sûr : je n'ai encore rien appris de solide "
                        f"sur « {q.strip()} ». Je vais l'ajouter à mes sujets d'étude.")
            snippet = ctx.strip().split("\n")[0][:300]
            return (f"D'après ce que j'ai en mémoire [1] : {snippet}… "
                    f"Voilà ce que je peux dire sur ta question.")
        return f"(mock) Réponse simulée à : {user[:150]}"

    def chat_json(self, messages: list[dict], **kw) -> dict:
        from app.services.llm import extract_json
        return extract_json(self.chat(messages, **kw))
