from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Events API"
    environment: str = "local"
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:19006"]

    database_url: str = "postgresql+asyncpg://events:events@localhost:5432/events"
    sync_database_url: str = "postgresql+psycopg://events:events@localhost:5432/events"

    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "events-media"
    minio_secure: bool = False

    mapbox_token: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
