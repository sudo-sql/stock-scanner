from __future__ import annotations

from decimal import Decimal
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    supabase_url: str = Field(default="", alias="SUPABASE_URL")
    supabase_anon_key: str = Field(default="", alias="SUPABASE_ANON_KEY")
    supabase_service_role_key: str = Field(default="", alias="SUPABASE_SERVICE_ROLE_KEY")
    database_url: str = Field(default="", alias="DATABASE_URL")

    backend_url: str = Field(default="http://localhost:8000", alias="BACKEND_URL")
    backend_cors_origins: str = Field(default="http://localhost:8501,http://127.0.0.1:8501", alias="BACKEND_CORS_ORIGINS")

    alpaca_api_key_id: str = Field(default="", alias="ALPACA_API_KEY_ID")
    alpaca_secret_key: str = Field(default="", alias="ALPACA_SECRET_KEY")
    alpaca_paper: bool = Field(default=True, alias="ALPACA_PAPER")

    scanner_min_price: Decimal = Field(default=Decimal("1.00"), alias="SCANNER_MIN_PRICE")
    scanner_max_price: Decimal = Field(default=Decimal("20.00"), alias="SCANNER_MAX_PRICE")
    scanner_min_daily_volume: int = Field(default=500_000, alias="SCANNER_MIN_DAILY_VOLUME")
    automated_min_confidence: Decimal = Field(default=Decimal("80"), alias="AUTOMATED_MIN_CONFIDENCE")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore", populate_by_name=True)

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]

    @property
    def alpaca_execution_enabled(self) -> bool:
        return bool(self.alpaca_api_key_id and self.alpaca_secret_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
