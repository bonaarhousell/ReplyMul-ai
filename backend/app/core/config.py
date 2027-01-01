from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    secret_key: str | None = None
    algorithm: str = "HS256"
    token_key: str | None = None
    access_token_expire_minutes: int = 45

    database_url: str | None = None
    db_username: str | None = None
    db_password: str | None = None
    db_host: str | None = None
    db_port: int | None = None
    db_name: str | None = None
    db_test_name: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
