"""
backend/app/transcription.py

faster-whisper transcription wrapper (SPEC.md §8).

Design:
- The WhisperModel is loaded exactly once at application startup via
  load_whisper_model() called from main.py's lifespan. It is stored in a
  module-level variable and reused for every request (SPEC.md §8.2).
- transcribe() is the only public function used by processing.py.
- All exceptions from faster-whisper are caught and converted to
  TranscriptionError with a safe user-facing message (SPEC.md §19).
- avg_logprob is used as an uncertainty indicator exactly as specified
  in SPEC.md §8.4 — not presented as a calibrated probability.

FFmpeg note (SPEC.md §9):
  WAV files are decoded directly by soundfile (no FFmpeg needed).
  MP3 and M4A files require FFmpeg in PATH.
  A warning is logged at startup if FFmpeg is not found.
"""

import logging
import shutil
from pathlib import Path

from app.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Module-level model singleton
# Set by load_whisper_model() at startup. Never reloaded per-request.
# ---------------------------------------------------------------------------

_model = None  # type: ignore[assignment]  # faster_whisper.WhisperModel once loaded


# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------


def load_whisper_model(model_size: str) -> None:
    """
    Load the faster-whisper model and store it in the module-level singleton.

    Called once from main.py's lifespan context manager at startup.
    On failure, raises RuntimeError so the application refuses to start
    rather than silently operating without a transcription backend.

    Args:
        model_size: Model identifier, e.g. "small", "base", "large-v3".
                    Controlled by WHISPER_MODEL_SIZE env var.
    """
    global _model

    # Warn early about FFmpeg so the log is clear at startup, not only at
    # first transcription attempt.
    if shutil.which("ffmpeg") is None:
        logger.warning(
            "FFmpeg not found in PATH. MP3 and M4A uploads will fail to "
            "transcribe. Install FFmpeg and add it to PATH. "
            "WAV files work without FFmpeg."
        )
    else:
        logger.info("FFmpeg detected: %s", shutil.which("ffmpeg"))

    logger.info(
        "Loading Whisper model '%s' (device=cpu, compute_type=int8, "
        "beam_size=%d, cpu_threads=%d)…",
        model_size,
        settings.whisper_beam_size,
        settings.whisper_cpu_threads,
    )

    try:
        from faster_whisper import WhisperModel  # noqa: PLC0415

        _model = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8",
            cpu_threads=settings.whisper_cpu_threads if settings.whisper_cpu_threads > 0 else 0,
        )
        logger.info("Whisper model '%s' loaded successfully.", model_size)

    except Exception as exc:
        logger.error("Failed to load Whisper model '%s': %s", model_size, exc)
        raise RuntimeError(
            f"Could not load Whisper model '{model_size}'. "
            "Ensure faster-whisper is installed and the model can be downloaded."
        ) from exc


# ---------------------------------------------------------------------------
# Transcription
# ---------------------------------------------------------------------------


def transcribe(audio_path: str, quality: str = "fast") -> dict:
    """
    Transcribe the audio file at `audio_path` using the loaded WhisperModel.

    Args:
        audio_path: Absolute path to the audio file on disk.
        quality: "fast" (beam_size=1) or "high" (beam_size=5).

    Returns:
        A dict with the following keys:
            transcript_text        — complete concatenated text
            segments               — list of {start, end, text, avg_logprob}
            detected_language      — ISO 639-1 language code (e.g. "en")
            language_probability   — model's confidence in the detected language
            low_confidence_segments— segments whose avg_logprob is below the
                                     configured threshold (not a calibrated
                                     probability — see SPEC.md §8.4)

    Raises:
        TranscriptionError: for any failure; message is safe to show the user.
    """
    if _model is None:
        raise TranscriptionError(
            "Transcription service is not available. Please restart the server."
        )

    audio_file = Path(audio_path)
    if not audio_file.exists():
        raise TranscriptionError(
            "Audio file could not be found. It may have been removed before "
            "processing began."
        )

    logger.info("Transcribing '%s' (quality=%s) …", audio_file.name, quality)

    # Determine beam size based on quality setting
    beam_size = 5 if quality == "high" else 1

    try:
        segments_iter, info = _model.transcribe(
            audio_path,
            beam_size=beam_size,
            language=None,  # auto-detect
            vad_filter=True,          # skip silence — fewer tokens, faster
            vad_parameters=dict(min_silence_duration_ms=500),
        )

        # Materialise the generator — transcription actually happens here.
        # Iterating lazily inside a loop that also writes to the DB would
        # interleave IO with network calls; materialise up front instead.
        raw_segments = list(segments_iter)

    except Exception as exc:
        logger.exception("faster-whisper raised an exception for '%s'.", audio_path)
        raise TranscriptionError(_safe_user_message(exc)) from exc

    # Build structured segment list
    segments: list[dict] = []
    text_parts: list[str] = []

    for seg in raw_segments:
        text = seg.text.strip()
        seg_dict = {
            "start": round(float(seg.start), 3),
            "end": round(float(seg.end), 3),
            "text": text,
            "avg_logprob": round(float(seg.avg_logprob), 6),
        }
        segments.append(seg_dict)
        if text:
            text_parts.append(text)

    transcript_text = " ".join(text_parts)

    # Flag segments whose confidence indicator is below the threshold.
    # Labelled as "low-confidence" per §8.4 — NOT as a percentage accuracy.
    threshold = settings.low_confidence_threshold
    low_confidence_segments = [s for s in segments if s["avg_logprob"] < threshold]

    logger.info(
        "Transcription complete — %d segment(s), %d chars, "
        "language=%s (prob=%.3f), low-confidence=%d/%d",
        len(segments),
        len(transcript_text),
        info.language,
        info.language_probability,
        len(low_confidence_segments),
        len(segments),
    )

    return {
        "transcript_text": transcript_text,
        "segments": segments,
        "detected_language": info.language,
        "language_probability": round(float(info.language_probability), 6),
        "low_confidence_segments": low_confidence_segments,
    }


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------


def _safe_user_message(exc: Exception) -> str:
    """
    Convert a faster-whisper / ctranslate2 exception to a safe user-facing
    message that does not expose internal paths, model names, or stack details.
    """
    msg = str(exc).lower()

    if "ffmpeg" in msg or "executable" in msg or "no such file" in msg:
        return (
            "The audio could not be processed. "
            "Ensure FFmpeg is installed and the file is a valid audio file."
        )
    if "memory" in msg or "out of memory" in msg or "oom" in msg:
        return (
            "The audio file is too large to process on this machine. "
            "Try a shorter recording."
        )
    if "invalid" in msg or "corrupt" in msg or "format" in msg or "decode" in msg:
        return "The audio could not be processed. Please try another file."

    # Generic fallback — never leak the original exception string
    return "Transcription failed. Please try again."


class TranscriptionError(Exception):
    """
    Raised when the transcription pipeline fails for any reason.

    The message is always safe to display to the user (no internal
    file paths, model details, or stack traces).
    """
