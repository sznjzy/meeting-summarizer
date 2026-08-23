"""
backend/app/main.py

FastAPI application entry point.

Responsibilities:
- Create the FastAPI app instance.
- Configure CORS so the Vite dev server can reach the API.
- Use a lifespan context manager to:
    * Create the uploads directory.
    * Create database tables on startup.
    * Load the Whisper model once on startup (Phase 3).
- Mount the API router.
- Provide a simple health-check endpoint.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from app.config import settings
from app.db import create_tables

logger = logging.getLogger(__name__)

# Directory where uploaded audio files are stored.
# Referenced here and in routes.py; must match.
UPLOADS_DIR = Path("uploads")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Runs once at startup and once at shutdown.

    Startup:
        - Ensure uploads directory exists.
        - Create SQLite tables if they do not yet exist.
        - Load the Whisper model (Phase 3).

    Shutdown:
        - Currently a no-op; cleanup added if required.
    """
    logger.info("Starting up Meeting Summarizer API…")

    # Inject bundled ffmpeg into PATH so faster-whisper can decode MP3/M4A.
    try:
        import static_ffmpeg  # noqa: PLC0415
        static_ffmpeg.add_paths()
        import shutil  # noqa: PLC0415
        logger.info("static-ffmpeg injected: %s", shutil.which("ffmpeg"))
    except Exception as _ffmpeg_err:
        logger.warning("static-ffmpeg not available: %s", _ffmpeg_err)

    # Ensure uploads directory exists.
    UPLOADS_DIR.mkdir(exist_ok=True)
    logger.info("Uploads directory ready: %s", UPLOADS_DIR.resolve())

    # Create database tables from ORM models.
    create_tables()
    logger.info("Database tables ready.")

    # Load the Whisper model once — reused for every transcription request.
    # Must be done at startup so the model is warm for the first upload
    # (SPEC.md §8.2: "The model must be loaded once and reused").
    from app.transcription import load_whisper_model  # noqa: PLC0415

    load_whisper_model(settings.whisper_model_size)

    yield  # Application runs here.

    logger.info("Shutting down Meeting Summarizer API.")


app = FastAPI(
    title="Meeting Summarizer",
    description=(
        "Transcribes meeting audio with faster-whisper and produces "
        "a grounded structured summary using an LLM."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

# Allow requests from the Vite dev server.
# In production this should be restricted to the actual frontend origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# API routes
# ---------------------------------------------------------------------------

from fastapi.staticfiles import StaticFiles
from app.routes import (
    router,
    limiter,
)  # noqa: E402  (import after app creation avoids circular import)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.include_router(router)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------


@app.get("/health", tags=["health"])
def health_check():
    """
    Simple liveness endpoint.
    Returns 200 while the server is running.
    """
    return {"status": "ok"}
