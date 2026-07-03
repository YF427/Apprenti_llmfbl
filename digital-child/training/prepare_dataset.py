"""Récupère le dataset depuis l'API (ou directement PostgreSQL) et prépare
train.jsonl / val.jsonl / replay.jsonl pour le Dojo.

Usage : python training/prepare_dataset.py [--api http://localhost:8000]
"""
import argparse
import json
import os
import random

import httpx

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="http://localhost:8000")
    ap.add_argument("--replay-ratio", type=float, default=0.15)
    args = ap.parse_args()

    os.makedirs(DATA_DIR, exist_ok=True)

    # 1. Demander à l'API d'exporter les exemples 'new' → train/val.jsonl
    r = httpx.post(f"{args.api}/learning/dataset/export", timeout=120)
    r.raise_for_status()
    print("Export API :", r.json())

    # L'API écrit dans son volume partagé ; côté hôte c'est ./training/data
    train_path = os.path.join(DATA_DIR, "train.jsonl")
    if not os.path.exists(train_path):
        raise SystemExit(f"{train_path} introuvable — vérifiez le montage "
                         "./training/data:/code/training_data")

    # 2. Tampon de répétition : mélange d'anciens exemples (anti-oubli catastrophique)
    replay_path = os.path.join(DATA_DIR, "replay.jsonl")
    archive_path = os.path.join(DATA_DIR, "archive.jsonl")
    new_lines = open(train_path, encoding="utf-8").read().splitlines()

    old_lines: list[str] = []
    if os.path.exists(archive_path):
        old_lines = open(archive_path, encoding="utf-8").read().splitlines()
    n_replay = int(len(new_lines) * args.replay_ratio)
    replay = random.sample(old_lines, min(n_replay, len(old_lines))) if old_lines else []
    with open(replay_path, "w", encoding="utf-8") as f:
        f.write("\n".join(replay))

    # 3. Archiver les nouveaux pour les futurs replays
    with open(archive_path, "a", encoding="utf-8") as f:
        for line in new_lines:
            f.write(line + "\n")

    print(f"train={len(new_lines)}  replay={len(replay)}  "
          f"archive={len(old_lines) + len(new_lines)}")


if __name__ == "__main__":
    main()
