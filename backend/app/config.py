"""
backend/app/config.py

All application configuration is read from environment variables here.
No configuration values are hardcoded anywhere else in the codebase.

Usage:
    from app.config import settings
    print(settings.whisper_model_size)
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from the .env file (or environment variables).
    See backend/.env.example for a full list of supported variables.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # --- LLM ---
    groq_api_key: str = ""
    gemini_api_key: str = ""

    # --- Whisper ---
    whisper_model_size: str = "small"

    # --- Database ---
    database_url: str = "sqlite:///./meetings.db"

    # --- Upload ---
    max_upload_bytes: int = 200 * 1024 * 1024  # 200 MB

    # --- Transcription quality ---
    low_confidence_threshold: float = -0.8

    # --- CORS ---
    frontend_origin: str = "http://localhost:5173"


# Single shared instance used throughout the application.
settings = Settings()
