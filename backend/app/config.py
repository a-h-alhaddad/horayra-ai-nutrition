"""Application settings, read from environment variables or the root .env file."""
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR.parent / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    storage_dir: Path = Path("storage")
    data_dir: Path = BACKEND_DIR / "data"

    ollama_base_url: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen2.5:3b"
    embed_model: str = "embeddinggemma"
    llm_context_window: int = 4096
    llm_max_tokens: int = 220
    llm_timeout_seconds: float = 600
    llm_keep_alive: str = "60m"

    rag_top_k: int = 4
    rag_min_score: float = 0.25  # calibrated for embeddinggemma
    agent_max_steps: int = 4
    # Languages where model-written remarks are shown (plan explanation, recommendation reason)
    ai_text_locales: list[str] = ["en"]

    email_mode: Literal["outbox", "smtp"] = "outbox"
    email_from: str = "Horayra AI Nutrition <no-reply@example.com>"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = True

    @property
    def storage_path(self) -> Path:
        path = self.storage_dir if self.storage_dir.is_absolute() else BACKEND_DIR / self.storage_dir
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
