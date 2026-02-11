# app/config.py
from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Application
    ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database - Firebase
    FIREBASE_CREDENTIALS_PATH: str = "./firebase-credentials.json"

    # Storage
    STORAGE_PATH: str = "./storage"
    MAX_FILE_SIZE_MB: int = 50

    # TTS Settings
    DEFAULT_TTS_ENGINE: str = "pyttsx3"
    TTS_CACHE_ENABLED: bool = False
    DEFAULT_SPEECH_RATE: int = 200
    DEFAULT_VOLUME: float = 0.9

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:19000",
        "http://localhost:19006",
        "http://localhost:8081"
    ]

    @property
    def pdf_storage_path(self) -> str:
        """Get path for PDF storage"""
        return os.path.join(self.STORAGE_PATH, "pdfs")

    @property
    def text_storage_path(self) -> str:
        """Get path for extracted text storage"""
        return os.path.join(self.STORAGE_PATH, "extracted_text")

    @property
    def cache_storage_path(self) -> str:
        """Get path for cache storage"""
        return os.path.join(self.STORAGE_PATH, "cache")

    @property
    def max_file_size_bytes(self) -> int:
        """Get max file size in bytes"""
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

    class Config:
        env_file = ".env"
        case_sensitive = True


# Create global settings instance
settings = Settings()
