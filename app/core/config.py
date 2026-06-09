from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Production RAG Platform"
    app_env: str = "local"
    database_url: str

    embedding_provider: str = "hash"
    openai_api_key: str | None = None
    openai_embedding_model: str = "text-embedding-3-small"

    generation_provider: str = "fake"
    openai_generation_model: str = "gpt-4.1-mini"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
