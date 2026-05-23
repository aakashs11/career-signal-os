from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../../.env", extra="ignore")

    app_env: str = Field(default="development", alias="APP_ENV")
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")

    database_url: str = Field(
        default="postgresql+psycopg://jobfit:jobfit@localhost:5432/jobfit",
        alias="DATABASE_URL",
    )

    cors_origins: str = Field(default="http://localhost:3000", alias="CORS_ORIGINS")
    council_bridge_url: str = Field(default="http://localhost:8090", alias="COUNCIL_BRIDGE_URL")
    playwright_fallback_enabled: bool = Field(
        default=True, alias="PLAYWRIGHT_FALLBACK_ENABLED"
    )
    review_mode_default: str = Field(default="single", alias="REVIEW_MODE_DEFAULT")
    single_review_model: str = Field(default="gpt-4.1-mini", alias="SINGLE_REVIEW_MODEL")
    council_protocol: str = Field(default="debate", alias="COUNCIL_PROTOCOL")
    council_max_rounds: int = Field(default=1, alias="COUNCIL_MAX_ROUNDS")
    resume_library_root: str = Field(
        default=".local/resume-library",
        alias="RESUME_LIBRARY_ROOT",
    )
    resume_data_root: str = Field(
        default=".local/resume-library/data",
        alias="RESUME_DATA_ROOT",
    )
    resume_output_root: str = Field(
        default=".local/resume-library/output",
        alias="RESUME_OUTPUT_ROOT",
    )

    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_base_url: str | None = Field(default=None, alias="OPENAI_BASE_URL")
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    anthropic_api_key: str | None = Field(default=None, alias="ANTHROPIC_API_KEY")
    serpapi_api_key: str | None = Field(default=None, alias="SERPAPI_API_KEY")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
