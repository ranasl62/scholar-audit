from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ScholarAudit"
    database_url: str | None = None
    openalex_email: str = "scholaraudit@example.com"
    openalex_api_key: str | None = None
    semantic_scholar_api_key: str | None = None
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    cache_ttl_days: int = 30
    max_works: int = 400
    works_page_size: int = 200
    crossref_doi_limit: int = 80
    crossref_concurrency: int = 3
    openalex_concurrency: int = 5
    request_timeout_seconds: float = 30.0
    scimago_csv: str = str(DATA_DIR / "scimagojr-2024-sample.csv")
    doaj_csv: str = str(DATA_DIR / "doaj-sample.csv")
    current_year: int = 2027

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def user_agent(self) -> str:
        return f"ScholarAudit/1.0 (mailto:{self.openalex_email})"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
