# config.py
from pydantic_settings import BaseSettings
from typing import Optional
from pathlib import Path

class Settings(BaseSettings):
    BOT_TOKEN: str
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str 
    DB_HOST: str
    DB_PORT: str
    ADMIN_IDS: list[int]  = [942913569,]

    @property
    def get_db_url(self):
        return f'postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}'

    class Config:
        env_file = Path(".env")
        env_file_encoding = "utf-8"
        extra = "ignore"

# Создаём экземпляр настроек
settings = Settings()