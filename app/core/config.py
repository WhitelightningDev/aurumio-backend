from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import AnyUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=(".env", ".env.local", ".env.example"), case_sensitive=False)

    APP_NAME: str = Field(default="Metals RSA")
    ENV: str = Field(default="dev")
    SECRET_KEY: str = Field(default="change-me")
    DATABASE_URL: str = Field(default="postgresql+asyncpg://postgres:postgres@localhost:5432/metals")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60)
    ALLOWED_ORIGINS: str = Field(default="http://localhost:5173")
    FILE_UPLOAD_DIR: str = Field(default="./uploads")

    ENABLE_SIGNUP_OTP: bool = Field(default=False)
    WHATSAPP_PROVIDER: str = Field(default="stub")
    SMS_PROVIDER: str = Field(default="stub")
    EMAIL_PROVIDER: str = Field(default="console")

    MAKER_FEE_BPS: int = Field(default=10)
    TAKER_FEE_BPS: int = Field(default=15)

    IDEMPOTENCY_TTL_SECONDS: int = Field(default=60 * 60 * 24)


@lru_cache()
def get_settings() -> Settings:
    return Settings()

