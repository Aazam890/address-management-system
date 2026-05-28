"""
app/config.py

Application-level settings loaded from environment variables (or .env file).
Using pydantic-settings ensures validation and type-coercion at startup.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All runtime configuration, sourced from environment / .env file."""

    # ── Application ──────────────────────────────────────────────────────────
    app_name: str = "Address Management System"
    app_version: str = "1.0.0"
    debug: bool = False

    # ── Database ──────────────────────────────────────────────────────────────
    # Async SQLite driver – use async+aiosqlite scheme for SQLAlchemy async engine
    database_url: str = "sqlite+aiosqlite:///./addresses.db"

    # ── Logging ───────────────────────────────────────────────────────────────
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a cached Settings singleton.

    Using @lru_cache means the .env file is parsed exactly once, keeping
    imports fast even when get_settings() is called from multiple modules.
    """
    return Settings()
