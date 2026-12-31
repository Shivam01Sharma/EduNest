from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    edunest_env: Literal["development", "test", "production"] = "development"
    pg_host: str = "localhost"
    pg_port: int = 55432
    pg_database: str = "edunest"
    pg_test_database: str = "edunest_test"
    pg_bin: str = ""
    pg_superuser: str = "postgres"
    pg_superuser_password: SecretStr = SecretStr("")
    pg_owner_password: SecretStr = SecretStr("")
    pg_app_password: SecretStr
    demo_password: SecretStr = SecretStr("")
    cookie_secure: bool = False
    session_hours: int = 12
    risk_model: str = "risk-1.0.0"
    gemini_api_key: SecretStr = SecretStr("")
    answer_model: str = "gemini-3.5-flash-lite"
    search_mode: Literal["meaning", "keyword", "hybrid", "hybrid_rerank"] = "meaning"  # results/rag.json

    def _url(self, user: str, password: SecretStr, database: str | None) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=user,
            password=password.get_secret_value(),
            host=self.pg_host,
            port=self.pg_port,
            database=database or self.pg_database,
        )

    def owner_url(self, database: str | None = None) -> URL:
        return self._url("edunest_owner", self.pg_owner_password, database)

    def app_url(self, database: str | None = None) -> URL:
        return self._url("edunest_app", self.pg_app_password, database)


@lru_cache
def get_settings() -> Settings:
    return Settings()
