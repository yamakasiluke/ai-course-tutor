from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    web_origin: str = "http://localhost:3000"

    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    deepseek_api_key: str | None = None

    deepseek_model: str = "deepseek/deepseek-chat"
    openai_model: str = "openai/gpt-4o-mini"
    anthropic_model: str = "anthropic/claude-3-5-haiku-latest"
    openai_reasoning_model: str = "openai/o4-mini"
    anthropic_safety_model: str = "anthropic/claude-3-5-sonnet-latest"

    daily_token_budget_per_student: int = 12_000
    max_input_chars: int = 4_000
    max_output_tokens: int = 700
    enable_provider_calls: bool = True

    database_url: str | None = None
    redis_url: str | None = None
    curriculum_dir: Path = Field(
        default_factory=lambda: Path(__file__).resolve().parents[2] / "curriculum"
    )

    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env", ".env.local", "../../.env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()

