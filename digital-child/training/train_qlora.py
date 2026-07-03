"""Le Dojo : QLoRA via Unsloth, puis export GGUF → Ollama.

    python training/train_qlora.py --config training/configs/qlora_v1.yaml
    python training/train_qlora.py --config ... --export-gguf-only

Boucle complète sur matériel modeste :
  dataset (Forge) → adaptateur LoRA → GGUF q4_k_m → `ollama create` →
  STUDENT_MODEL=digital-child:vX → l'enfant répond désormais avec ses acquis.
"""
import argparse
import json
import os

import yaml


def load_cfg(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_jsonl_dataset(paths: list[str]):
    from datasets import Dataset
    rows = []
    for p in paths:
        if p and os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                rows += [json.loads(line) for line in f if line.strip()]
    if not rows:
        raise SystemExit("Dataset vide — lancez d'abord prepare_dataset.py")
    return Dataset.from_list(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--export-gguf-only", action="store_true")
    args = ap.parse_args()
    cfg = load_cfg(args.config)

    from unsloth import FastLanguageModel  # import tardif (nécessite GPU)

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=cfg["base_model"],
        max_seq_length=cfg["max_seq_length"],
        load_in_4bit=cfg["load_in_4bit"],
    )

    adapter_dir = cfg["output"]["adapter_dir"]

    if not args.export_gguf_only:
        model = FastLanguageModel.get_peft_model(
            model,
            r=cfg["lora"]["r"],
            lora_alpha=cfg["lora"]["alpha"],
            lora_dropout=cfg["lora"]["dropout"],
            target_modules=cfg["lora"]["target_modules"],
            use_gradient_checkpointing="unsloth",
            random_state=cfg["train"]["seed"],
        )

        dataset = load_jsonl_dataset([cfg["train"]["train_file"],
                                      cfg["train"]["replay_file"]])

        def to_text(ex):
            return {"text": tokenizer.apply_chat_template(
                ex["messages"], tokenize=False, add_generation_prompt=False)}

        dataset = dataset.map(to_text, remove_columns=dataset.column_names)

        from transformers import TrainingArguments
        from trl import SFTTrainer

        trainer = SFTTrainer(
            model=model,
            tokenizer=tokenizer,
            train_dataset=dataset,
            dataset_text_field="text",
            max_seq_length=cfg["max_seq_length"],
            args=TrainingArguments(
                output_dir=adapter_dir,
                num_train_epochs=cfg["train"]["epochs"],
                per_device_train_batch_size=cfg["train"]["batch_size"],
                gradient_accumulation_steps=cfg["train"]["gradient_accumulation"],
                learning_rate=float(cfg["train"]["learning_rate"]),
                warmup_ratio=cfg["train"]["warmup_ratio"],
                logging_steps=cfg["train"]["logging_steps"],
                optim="adamw_8bit",
                bf16=True,
                seed=cfg["train"]["seed"],
                report_to="none",
            ),
        )
        trainer.train()
        model.save_pretrained(adapter_dir)
        tokenizer.save_pretrained(adapter_dir)
        print(f"✅ Adaptateur sauvegardé : {adapter_dir}")

    # Export GGUF → Ollama
    gguf_dir = cfg["output"]["gguf_dir"]
    model.save_pretrained_gguf(gguf_dir, tokenizer,
                               quantization_method=cfg["output"]["gguf_quant"])
    tag = cfg["output"]["ollama_tag"]
    print(f"""✅ GGUF exporté : {gguf_dir}
Étapes suivantes :
  1. ollama create {tag} -f {gguf_dir}/Modelfile   (ou créer un Modelfile pointant le .gguf)
  2. python training/evaluate.py --model {tag}      (non-régression sur l'ancrage !)
  3. Si OK : STUDENT_MODEL={tag} dans .env, puis docker compose restart api worker""")


if __name__ == "__main__":
    main()
