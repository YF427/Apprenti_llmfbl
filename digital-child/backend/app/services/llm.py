"""Client LLM unifié (API compatibles OpenAI : Ollama, OpenRouter, vLLM, llama.cpp).

- `student()`  : le noyau local (l'enfant)
- `teachers()` : le collège de professeurs distants
- `judge()`    : le modèle notateur (jamais le même que le générateur si possible)
"""
import json
import re
import time

import httpx

from app.config import settings


class LLMClient:
    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 120.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def chat(self, messages: list[dict], temperature: float = 0.7,
             max_tokens: int = 2048, retries: int = 2) -> str:
        payload = {"model": self.model, "messages": messages,
                   "temperature": temperature, "max_tokens": max_tokens}
        headers = {"Authorization": f"Bearer {self.api_key}"}
        last_err: Exception | None = None
        for attempt in range(retries + 1):
            try:
                r = httpx.post(f"{self.base_url}/chat/completions", json=payload,
                               headers=headers, timeout=self.timeout)
                r.raise_for_status()
                return r.json()["choices"][0]["message"]["content"] or ""
            except Exception as e:  # réseau, 429, 5xx
                last_err = e
                time.sleep(2 ** attempt)
        raise RuntimeError(f"LLM {self.model} injoignable: {last_err}")

    def chat_json(self, messages: list[dict], temperature: float = 0.3,
                  max_tokens: int = 2048) -> dict:
        """Chat + extraction JSON robuste (les petits modèles bavardent autour)."""
        raw = self.chat(messages, temperature=temperature, max_tokens=max_tokens)
        return extract_json(raw)


def extract_json(raw: str) -> dict:
    raw = raw.strip()
    # retirer un éventuel bloc <think>...</think> (modèles de raisonnement)
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    # retirer les fences markdown
    m = re.search(r"```(?:json)?\s*(.*?)```", raw, flags=re.DOTALL)
    if m:
        raw = m.group(1).strip()
    # isoler le premier objet JSON
    start = raw.find("{")
    if start == -1:
        raise ValueError(f"Pas de JSON dans: {raw[:200]}")
    depth = 0
    for i, ch in enumerate(raw[start:], start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(raw[start:i + 1])
    raise ValueError(f"JSON incomplet: {raw[:200]}")


def _mock():
    from app.services.mock_llm import MockLLM
    return MockLLM


def student() -> LLMClient:
    if settings.llm_mode == "mock":
        return _mock()("mock-student")
    return LLMClient(settings.student_base_url, settings.student_api_key,
                     settings.student_model)


def teachers() -> list[LLMClient]:
    if settings.llm_mode == "mock":
        return [_mock()("mock-teacher-a"), _mock()("mock-teacher-b")]
    return [LLMClient(settings.teacher_base_url, settings.openrouter_api_key, m)
            for m in settings.teacher_model_list]


def teacher(index: int = 0) -> LLMClient:
    pool = teachers()
    return pool[index % len(pool)]


def judge() -> LLMClient:
    if settings.llm_mode == "mock":
        return _mock()("mock-judge")
    return LLMClient(settings.teacher_base_url, settings.openrouter_api_key,
                     settings.judge_model)
