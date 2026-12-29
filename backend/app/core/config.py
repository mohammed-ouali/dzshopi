from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    app_name: str
    debug: bool
    database_url: str
    postgres_db: str
    postgres_user: str
    postgres_password: str
    version: str
    imagekit_public_key: str
    imagekit_private_key: str
    imagekit_url_endpoint: str
    secret_key: str
    algorithm: str
    access_token_expire_minutes: int
    refresh_token_expire_days: int
    redis_url: str
    resend_api_key: str
    frontend_url: str

    model_config = SettingsConfigDict(
        env_file=(BASE_DIR / ".env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
