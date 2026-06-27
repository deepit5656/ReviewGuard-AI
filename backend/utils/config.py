"""
Centralised application configuration using Pydantic Settings.
All values are read from environment variables (or .env file).
Validated at startup — missing required fields raise a clear error immediately.
"""
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Resolve .env relative to ReviewGuard-AI/ root regardless of CWD
        env_file=str(Path(__file__).parent.parent.parent / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


    # ── Application ──────────────────────────────────────────────────────────
    app_name: str = "ReviewGuard-AI"
    app_version: str = "1.0.0"
    debug: bool = False

    # ── Server ───────────────────────────────────────────────────────────────
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    frontend_url: str = "http://localhost:5173"

    # ── MongoDB ──────────────────────────────────────────────────────────────
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "ReviewGuard-AI"

    # ── JWT ──────────────────────────────────────────────────────────────────
    jwt_secret_key: str = Field(default="dev-secret-change-in-production")
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    jwt_refresh_token_expire_days: int = 7

    # ── ML ───────────────────────────────────────────────────────────────────
    ml_artifacts_dir: Path = Path("../ml_artifacts")
    dataset_path: Path = Path("../fake reviews dataset.csv")
    enable_bert_comparison: bool = False

    @property
    def artifacts_path(self) -> Path:
        """Resolve artifacts directory relative to the backend package."""
        base = Path(__file__).parent.parent
        return (base / self.ml_artifacts_dir).resolve()

    @property
    def dataset_full_path(self) -> Path:
        base = Path(__file__).parent.parent
        return (base / self.dataset_path).resolve()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings singleton — read once, reused everywhere."""
    return Settings()
