"""Load settings from environment."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Prefer .env in repo root (parent of backend/)
_env_path = Path(__file__).resolve().parent.parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_env_path if _env_path.exists() else ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Neo4j
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = ""

    # LLM
    llm_provider: str = "groq"
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-70b-versatile"

    # Embeddings (OpenAI or compatible)
    openai_api_key: str = ""
    embedding_model: str = "text-embedding-3-small"
    embedding_dim: int = 1536

    # CORS
    cors_origins: str = "http://localhost:5500,http://127.0.0.1:5500"


def get_cors_origins() -> list[str]:
    return [o.strip() for o in Settings().cors_origins.split(",") if o.strip()]
