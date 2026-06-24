"""Application configuration, loaded from the environment (12-factor).

Every setting is documented in `.env.example`. Defaults are safe for local dev;
production overrides come from the platform secret manager.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    # --- App ---
    environment: str = "development"
    app_name: str = "She'll Be Hired"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:3000"

    # --- Security ---
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30
    jwt_algorithm: str = "HS256"

    # --- Database ---
    database_url: str = "postgresql+asyncpg://shbh:shbh@db:5432/shellbehired"

    # --- Redis ---
    redis_url: str = "redis://redis:6379/0"

    # --- Claude / Anthropic ---
    claude_api_key: str = ""
    claude_model_primary: str = "claude-opus-4-8"
    claude_model_fast: str = "claude-haiku-4-5-20251001"
    claude_max_tokens: int = 4096

    # --- Embeddings ---
    embeddings_provider: str = "fake"  # voyage | openai | fake
    embeddings_model: str = "voyage-3"
    embeddings_dimensions: int = 1024
    voyage_api_key: str = ""
    openai_api_key: str = ""

    # --- Object storage ---
    storage_provider: str = "local"  # s3 | local
    s3_endpoint_url: str = "http://minio:9000"
    s3_bucket: str = "shellbehired"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_region: str = "ap-southeast-2"
    local_storage_dir: str = "/tmp/shbh-storage"

    # --- LaTeX ---
    latex_render_mode: str = "subprocess"  # subprocess | service
    latex_render_service_url: str = "http://renderer:8080"
    latex_render_timeout_seconds: int = 60
    latex_templates_dir: str = "latex_templates"

    # --- Stripe ---
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_subscription_monthly: str = ""
    stripe_price_credit_pack: str = ""
    currency: str = "aud"

    # --- Credits / plan economics ---
    subscription_monthly_credits: int = 50
    credit_pack_size: int = 10

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def ai_offline(self) -> bool:
        """True when no Claude key is configured — agents use the deterministic stub.

        This is what lets the whole pipeline (and the test suite) run offline.
        """
        return not self.claude_api_key


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
