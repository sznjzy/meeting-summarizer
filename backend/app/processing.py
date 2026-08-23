"""
backend/app/processing.py

Background processing pipeline (SPEC.md §7).

This module contains the single function `run_processing_pipeline` that
FastAPI's BackgroundTasks calls after a successful upload.

IMPORTANT: This function creates its own database session.
It MUST NOT receive or reuse the request session — the request session
is closed before the background task runs.

Failure contract (SPEC.md §7):
    - Any stage failure sets status = 'failed' with a safe error message.
    - All results from earlier stages are kept in the database.
    - This function must never raise an unhandled exception.
"""

import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from app.db import SessionLocal
from app.models import Meeting
from app.transcription import TranscriptionError, transcribe
from app.config import settings

logger = logging.getLogger(__name__)

# Dedicated thread pool for CPU-bound transcription and blocking LLM network calls.
# This prevents starvation of the main FastAPI thread pool.
cpu_bound_executor = ThreadPoolExecutor(max_workers=2)

async def run_processing_pipeline(meeting_id: int, audio_path: str, quality: str = "fast") -> None:
    """
    Orchestrate all processing stages for a meeting.

    Called by FastAPI BackgroundTasks — catches all exceptions internally
    and records failures in the database rather than propagating them.

    Args:
        meeting_id: Primary key of the Meeting record to update.
        audio_path: Absolute path to the saved audio file on disk.
        quality: Processing quality setting ("fast" or "high").
    """
    db = SessionLocal()
    meeting: Meeting | None = None

    try:
        meeting = db.get(Meeting, meeting_id)
        if meeting is None:
            logger.error("Background task: meeting %d not found. Aborting.", meeting_id)
            return

        # ------------------------------------------------------------------
        # Stage 1 — Transcription  (SPEC.md §8)
        # ------------------------------------------------------------------
        meeting.status = "transcribing"
        meeting.processing_started_at = datetime.now(timezone.utc)
        db.commit()
        logger.info("Meeting %d: transcription stage started. Quality: %s", meeting_id, quality)

        try:
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(cpu_bound_executor, transcribe, audio_path, quality)
        except TranscriptionError as exc:
            logger.warning("Meeting %d: transcription failed — %s", meeting_id, exc)
            _mark_failed(db, meeting, str(exc))
            return

        # Store all transcription artefacts before moving to next stage.
        # Even if a later stage fails, the transcript is preserved (SPEC §7).
        meeting.transcript_text = result["transcript_text"]
        meeting.set_transcript_segments(result["segments"])
        meeting.detected_language = result["detected_language"]
        meeting.language_probability = result["language_probability"]
        meeting.set_low_confidence_segments(result["low_confidence_segments"])
        db.commit()

        logger.info(
            "Meeting %d: transcription stored — %d chars, lang=%s (%.3f), "
            "%d segment(s), %d low-confidence segment(s).",
            meeting_id,
            len(result["transcript_text"]),
            result["detected_language"],
            result["language_probability"],
            len(result["segments"]),
            len(result["low_confidence_segments"]),
        )

        # ------------------------------------------------------------------
        # Stage 2 — LLM summary  (Phase 4)
        # ------------------------------------------------------------------
        from app.prompts import (
            SUMMARY_SYSTEM_PROMPT,
            SUMMARY_USER_PROMPT_TEMPLATE,
            HIGH_QUALITY_SUMMARY_USER_PROMPT_TEMPLATE,
        )
        from app.llm import generate_summary, generate_summary_chunked

        meeting.status = "summarizing"
        db.commit()
        logger.info("Meeting %d: summarization stage started.", meeting_id)

        try:
            # Annotate low-confidence segments inline so the LLM can hedge.
            annotated_transcript = _annotate_low_confidence(
                result["transcript_text"],
                result["segments"],
                result["low_confidence_segments"],
            )

            # Choose prompt based on quality setting
            prompt_template = (
                HIGH_QUALITY_SUMMARY_USER_PROMPT_TEMPLATE
                if quality == "high"
                else SUMMARY_USER_PROMPT_TEMPLATE
            )

            word_count = len(annotated_transcript.split())
            threshold = settings.chunk_threshold_words

            if word_count > threshold:
                logger.info(
                    "Meeting %d: transcript has %d words (threshold=%d), using chunked summarization.",
                    meeting_id, word_count, threshold,
                )
                summary_dict, provider = await loop.run_in_executor(
                    cpu_bound_executor,
                    generate_summary_chunked,
                    SUMMARY_SYSTEM_PROMPT,
                    annotated_transcript,
                    quality,
                    settings.chunk_threshold_words,
                    settings.chunk_overlap_words,
                )
            else:
                user_prompt = prompt_template.format(transcript_text=annotated_transcript)
                summary_dict, provider = await loop.run_in_executor(
                    cpu_bound_executor, generate_summary, SUMMARY_SYSTEM_PROMPT, user_prompt, quality
                )

            meeting.set_summary(summary_dict)
            meeting.llm_provider_used = provider
            db.commit()
            logger.info(
                "Meeting %d: summary stored successfully using %s.",
                meeting_id,
                provider,
            )
        except Exception as exc:
            logger.warning("Meeting %d: summarization failed — %s", meeting_id, exc)
            _mark_failed(db, meeting, "Failed to generate summary.")
            return

        # ------------------------------------------------------------------
        # Stage 3 — Grounding verification  (Phase 5)
        # ------------------------------------------------------------------
        from app.llm import verify_summary

        meeting.status = "verifying"
        db.commit()
        logger.info("Meeting %d: verification stage started.", meeting_id)

        try:
            verification_dict, verif_provider = await loop.run_in_executor(
                cpu_bound_executor, verify_summary, result["transcript_text"], summary_dict, quality
            )
            meeting.set_verification(verification_dict)
            db.commit()
            logger.info(
                "Meeting %d: verification stored successfully using %s.",
                meeting_id,
                verif_provider,
            )
        except Exception as exc:
            logger.warning("Meeting %d: verification failed — %s", meeting_id, exc)
            _mark_failed(db, meeting, "Failed to verify summary.")
            return

        # ------------------------------------------------------------------
        # Done
        # ------------------------------------------------------------------
        meeting.status = "done"
        meeting.processing_completed_at = datetime.now(timezone.utc)
        db.commit()
        logger.info(
            "Meeting %d: pipeline complete.",
            meeting_id,
        )

    except Exception:
        # Unexpected error — log full traceback server-side, safe message to user.
        logger.exception(
            "Meeting %d: unexpected error in processing pipeline.", meeting_id
        )
        _mark_failed(
            db,
            meeting,
            "An unexpected error occurred during processing. Please try again.",
        )

    finally:
        db.close()


def _mark_failed(
    db: SessionLocal,  # type: ignore[valid-type]
    meeting: Meeting | None,
    message: str,
) -> None:
    """
    Set the meeting status to 'failed' and record a safe user-facing error.
    Silent no-op if meeting is None (lookup failed before status could be set).
    """
    if meeting is None:
        return
    try:
        meeting.status = "failed"
        meeting.error_message = message
        meeting.processing_completed_at = datetime.now(timezone.utc)
        db.commit()
        logger.info("Meeting %d marked as failed: %s", meeting.id, message)
    except Exception:
        logger.exception(
            "Could not mark meeting %s as failed.", meeting.id
        )


def _annotate_low_confidence(
    transcript_text: str,
    segments: list[dict],
    low_confidence_segments: list[dict],
) -> str:
    """
    Annotate the transcript with [LOW CONFIDENCE] markers for segments that
    have a low avg_logprob, so the LLM is aware they may be inaccurate.

    If the segment list is empty or no low-confidence segments exist,
    returns the original transcript text unchanged.
    """
    if not segments or not low_confidence_segments:
        return transcript_text

    # Build a set of start times for fast lookup
    lc_starts = {round(seg["start"], 1) for seg in low_confidence_segments}

    annotated_parts = []
    for seg in segments:
        text = seg.get("text", "").strip()
        if round(seg.get("start", -1), 1) in lc_starts:
            annotated_parts.append(f"[LOW CONFIDENCE: {text}]")
        else:
            annotated_parts.append(text)

    return " ".join(annotated_parts)
