from datetime import timedelta
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-only-change-me"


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

    secret_key: str = DEV_SECRET
    access_token_ttl: timedelta = timedelta(minutes=30)
    refresh_token_ttl: timedelta = timedelta(days=7)
    verification_token_ttl: timedelta = timedelta(hours=24)
    password_reset_token_ttl: timedelta = timedelta(hours=1)
    allow_unverified_provider_tokens: bool = True

    @model_validator(mode="after")
    def harden_production(self) -> "Settings":
        if self.environment != "production":
            return self
        if self.secret_key == DEV_SECRET:
            raise ValueError("SECRET_KEY must be set explicitly in production")
        self.allow_unverified_provider_tokens = False
        return self



@lru_cache
def get_settings() -> Settings:
    return Settings()
