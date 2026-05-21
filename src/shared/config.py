from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openwa_url: str = "http://localhost:2785"
    openwa_api_key: str = ""
    openwa_session_id: str = ""
    port: int = 8000
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/whatsapp"
    groq_api_key: str = ""
    access_pin: str = ""  # Legado — reemplazado por invite codes
    admin_phone: str = ""  # Número del admin sin + ni espacios (ej: 51999888777)
    timezone: str = "America/Lima"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
