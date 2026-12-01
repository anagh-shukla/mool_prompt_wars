"""Application settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for MOOL API."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://mool_app:change_me@localhost:5432/mool"
    mool_secret_key: str = ""
    mool_pii_salt: str = ""
    mool_cookie_secure: bool = False
    mool_cors_origins: str = "http://localhost:3000"
    mool_demo_mode: bool = True
    mool_k_anonymity: int = 5
    mool_enable_llm_narration: bool = False
    mool_enable_consented_stt: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [o.strip() for o in self.mool_cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
