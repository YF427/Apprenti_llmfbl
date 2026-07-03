"""Configuration centrale — tout est surchargeable par variable d'environnement."""
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Infrastructure
    database_url: str = "postgresql+psycopg://digital:child@localhost:5432/digitalchild"
    redis_url: str = "redis://localhost:6379/0"
    qdrant_url: str = "http://localhost:6333"  # ou "local:/chemin" (Qdrant embarqué, sans serveur)

    # Mode : "live" (vrais modèles) | "mock" (démo sans GPU ni API, LLM simulé)
    llm_mode: str = "live"
    celery_eager: bool = False  # true = tâches exécutées inline (démo sans worker/redis)

    # Étudiant (LLM local, API compatible OpenAI)
    student_base_url: str = "http://localhost:11434/v1"
    student_api_key: str = "ollama"
    student_model: str = "qwen3:4b"

    # Professeurs
    teacher_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_api_key: str = ""
    teacher_models: str = "deepseek/deepseek-chat"  # séparés par des virgules
    judge_model: str = "deepseek/deepseek-chat"

    # Embeddings
    embed_base_url: str = "http://localhost:11434"
    embed_model: str = "nomic-embed-text"
    embed_dim: int = 768

    # Boucle d'apprentissage
    loop_minutes: int = 60
    max_cycle_calls: int = 25
    low_confidence_threshold: float = 0.55
    quality_threshold: float = 7.0
    dedup_sim_threshold: float = 0.92
    qa_per_session: int = 6
    web_results_per_query: int = 4
    dataset_train_threshold: int = 500
    self_report_cron: str = "0 3 * * *"

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def teacher_model_list(self) -> list[str]:
        return [m.strip() for m in self.teacher_models.split(",") if m.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
