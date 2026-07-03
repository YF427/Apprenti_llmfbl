"""Évaluation hors-ligne d'un modèle candidat sur la suite d'ancrage gelée.

Compare candidat vs modèle actif AVANT de promouvoir : c'est le garde-fou
anti-régression (l'enfant ne doit pas désapprendre en apprenant).

    python training/evaluate.py --model digital-child:v1 --suite training/data/anchor_suite.jsonl
"""
import argparse
import json

import httpx

OLLAMA = "http://localhost:11434/v1"


def ask(model: str, question: str) -> str:
    r = httpx.post(f"{OLLAMA}/chat/completions", timeout=120, json={
        "model": model, "temperature": 0.2, "max_tokens": 512,
        "messages": [{"role": "system",
                      "content": "Réponds avec exactitude et concision."},
                     {"role": "user", "content": question}]})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def grade_keyword(answer: str, reference: dict) -> bool:
    """Notation V1 sans juge : mots-clés obligatoires (champ 'keywords' de la suite)."""
    keywords = reference.get("keywords", [])
    if not keywords:
        return reference.get("answer", "").lower()[:40] in answer.lower()
    return all(k.lower() in answer.lower() for k in keywords)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--suite", default="training/data/anchor_suite.jsonl")
    ap.add_argument("--baseline", default=None,
                    help="modèle actif à comparer (optionnel)")
    args = ap.parse_args()

    with open(args.suite, encoding="utf-8") as f:
        suite = [json.loads(line) for line in f if line.strip()]

    models = [args.model] + ([args.baseline] if args.baseline else [])
    scores = {}
    for model in models:
        ok = 0
        for item in suite:
            try:
                if grade_keyword(ask(model, item["question"]), item):
                    ok += 1
            except Exception as e:
                print(f"  ⚠ {model}: {e}")
        scores[model] = ok / len(suite) if suite else 0
        print(f"{model}: {ok}/{len(suite)} = {scores[model]:.1%}")

    if args.baseline:
        if scores[args.model] >= scores[args.baseline] - 0.02:
            print("✅ PROMOTION AUTORISÉE (pas de régression significative)")
        else:
            print("❌ RÉGRESSION — ne pas promouvoir, inspecter le dataset")


if __name__ == "__main__":
    main()
