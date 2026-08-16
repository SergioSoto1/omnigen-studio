"""
Application configuration using pydantic-settings.
All settings are loaded from environment variables / .env file.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    # Database
    database_url: str = "sqlite+aiosqlite:///./omnigen.db"

    # Storage
    storage_path: str = "./storage/outputs"

    # Provider API Keys
    kling_api_key: str = ""
    bytedance_api_key: str = ""

    # Polling
    poll_interval_seconds: int = 5
    max_poll_attempts: int = 120

    @property
    def storage_dir(self) -> Path:
        """Resolved storage directory path."""
        path = Path(self.storage_path)
        path.mkdir(parents=True, exist_ok=True)
        return path


# Singleton instance
settings = Settings()
