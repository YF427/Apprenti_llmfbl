.PHONY: up down logs cycle ingest dataset train export-gguf eval test

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f api worker beat

cycle:  ## déclenche un cycle d'étude immédiat
	curl -s -X POST http://localhost:8000/curiosity/cycle | python -m json.tool

ingest: ## make ingest FILE=chemin.pdf
	curl -s -F "file=@$(FILE)" http://localhost:8000/documents/upload | python -m json.tool

dataset: ## exporte le dataset d'entraînement en JSONL
	curl -s -X POST http://localhost:8000/learning/dataset/export | python -m json.tool

train:  ## QLoRA (nécessite GPU + pip install -r training/requirements.txt)
	python training/prepare_dataset.py && python training/train_qlora.py --config training/configs/qlora_v1.yaml

export-gguf:
	python training/train_qlora.py --config training/configs/qlora_v1.yaml --export-gguf-only

eval:
	python training/evaluate.py --suite training/data/anchor_suite.jsonl

test:
	cd backend && python -m pytest tests/ -q
