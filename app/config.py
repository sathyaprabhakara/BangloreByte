from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "BangaloreByte API"
    app_env: str = "dev"
    app_port: int = 8000

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "phi3:mini"
    ollama_timeout_seconds: int = 20
    openweather_api_key: str = ""
    openweather_city: str = "Bangalore"
    gemini_api_key: str = ""
    gemini_model: str = ""

    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 120

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
