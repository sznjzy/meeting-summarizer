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
    groq_model: str = "openai/gpt-oss-20b"
    gemini_model: str = "gemini-3.6-flash"

    # --- Whisper ---
    whisper_model_size: str = "base"
    # beam_size=1 (greedy) is ~3x faster than beam_size=5 with minimal accuracy loss
    # on clear speech. Raise to 3-5 for noisy or accented audio.
    whisper_beam_size: int = 1
    # Number of CPU threads for CTranslate2. 0 = use all available cores.
    whisper_cpu_threads: int = 0

    # --- Database ---
    database_url: str = "sqlite:///./meetings.db"

    # --- Upload ---
    max_upload_bytes: int = 200 * 1024 * 1024  # 200 MB

    # --- Transcription quality ---
    low_confidence_threshold: float = -0.8

    # --- Chunked summarization ---
    # Transcripts exceeding this word count are split into chunks before summarization.
    # This prevents context-window overflow on long meetings (e.g., 1h+).
    chunk_threshold_words: int = 6000
    # Number of words to overlap between consecutive chunks to preserve context.
    chunk_overlap_words: int = 150

    # --- CORS ---
    frontend_origin: str = "http://localhost:5173"


# Single shared instance used throughout the application.
settings = Settings()
