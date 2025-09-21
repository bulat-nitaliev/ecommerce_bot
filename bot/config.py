# config.py
from pydantic_settings import BaseSettings
from typing import Optional
from pathlib import Path

class Settings(BaseSettings):
    BOT_TOKEN: str
    DATABASE_URL: str
    WEBHOOK_URL: Optional[str] = "http://localhost:8000"  # для интеграции с API (опционально)
    ADMIN_IDS: list[int]  = [942913569,]

    class Config:
        env_file = Path(".env")
        env_file_encoding = "utf-8"
        extra = "ignore"

# Создаём экземпляр настроек
settings = Settings()