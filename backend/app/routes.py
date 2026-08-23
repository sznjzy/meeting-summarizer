"""
backend/app/routes.py

All API route handlers for meeting management (SPEC.md §6).

Endpoints:
    POST /api/meetings/upload         — upload + validate + create record + start processing
    GET  /api/meetings/{id}/status    — lightweight status poll
    GET  /api/meetings/{id}           — full meeting result
    GET  /api/meetings                — history list

Route handlers are responsible for:
    - Input validation with clear user-facing error messages.
    - Mapping ORM objects to response schemas (never returning ORM objects directly).
    - Starting the background pipeline via FastAPI BackgroundTasks.

Application logic lives in processing.py, transcription.py, and llm.py.
"""

import logging
import os
from pathlib import Path

import aiofiles
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import settings
from app.db import get_db
from app.models import Meeting
from app.processing import run_processing_pipeline
from app.schemas import (
    ActionItem,
    FlaggedItem,
    MeetingDetailResponse,
    MeetingListItem,
    MeetingStatusResponse,
    MeetingUploadResponse,
    SummaryResult,
    TranscriptSegment,
    VerificationResult,
)

logger = logging.getLogger(__name__)

limiter = Limiter(key_func=get_remote_address)
router = APIRouter(prefix="/api/meetings", tags=["meetings"])

# Supported audio formats (SPEC.md §9).
ALLOWED_EXTENSIONS: frozenset[str] = frozenset({".mp3", ".wav", ".m4a"})

# Upload directory — created at app startup in main.py.
UPLOADS_DIR = Path("uploads")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _meeting_to_detail(meeting: Meeting) -> MeetingDetailResponse:
    """
    Map a Meeting ORM object to a MeetingDetailResponse.

    JSON columns are deserialised here; the schema objects are never None
    unless the corresponding processing stage has not yet completed.
    """
    raw_segments = meeting.get_transcript_segments()
    raw_low_conf = meeting.get_low_confidence_segments()
    summary_data = meeting.get_summary()
    verification_data = meeting.get_verification()

    summary: SummaryResult | None = None
    if summary_data:
        summary = SummaryResult(
            meeting_title=summary_data.get("meeting_title", ""),
            decisions=summary_data.get("decisions", []),
            action_items=[
                ActionItem(**ai) for ai in summary_data.get("action_items", [])
            ],
            open_questions=summary_data.get("open_questions", []),
        )

    verification: VerificationResult | None = None
    if verification_data:
        verification = VerificationResult(
            fully_grounded=verification_data.get("fully_grounded", False),
            flagged_items=[
                FlaggedItem(**fi) for fi in verification_data.get("flagged_items", [])
            ],
        )

    return MeetingDetailResponse(
        meeting_id=meeting.id,
        filename=meeting.filename,
        status=meeting.status,
        created_at=meeting.created_at,
        processing_started_at=meeting.processing_started_at,
        processing_completed_at=meeting.processing_completed_at,
        transcript_text=meeting.transcript_text,
        transcript_segments=(
            [TranscriptSegment(**s) for s in raw_segments]
            if meeting.transcript_segments is not None
            else None
        ),
        detected_language=meeting.detected_language,
        language_probability=meeting.language_probability,
        low_confidence_segments=(
            [TranscriptSegment(**s) for s in raw_low_conf]
            if meeting.low_confidence_segments is not None
            else None
        ),
        summary=summary,
        verification=verification,
        llm_provider_used=meeting.llm_provider_used,
        error_message=meeting.error_message,
    )


# ---------------------------------------------------------------------------
# Upload  (SPEC.md §6.1)
# ---------------------------------------------------------------------------


@router.post("/upload", response_model=MeetingUploadResponse, status_code=202)
@limiter.limit("5/minute")
async def upload_meeting(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    quality: str = Form("fast"),
    db: Session = Depends(get_db),
) -> MeetingUploadResponse:
    """
    Accept an audio file upload, validate it, persist a Meeting record,
    and launch background processing.

    Returns immediately with the meeting_id and status="pending".
    The client should poll GET /api/meetings/{id}/status to track progress.
    """
    # --- Validate file extension ---
    original_name: str = file.filename or ""
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Please upload a supported audio file (mp3, wav, m4a).",
        )

    # --- Sanitise filename (strip any directory components from the name) ---
    safe_name = Path(original_name).name

    # --- Create database record ---
    meeting = Meeting(filename=safe_name, status="pending")
    db.add(meeting)
    db.commit()
    db.refresh(meeting)

    # --- Stream file to disk (Fixing Memory Exhaustion) ---
    UPLOADS_DIR.mkdir(exist_ok=True)
    disk_filename = f"{meeting.id}_{safe_name}"
    audio_path = UPLOADS_DIR / disk_filename
    
    total_size = 0
    max_bytes = settings.max_upload_bytes
    
    try:
        async with aiofiles.open(audio_path, 'wb') as out_file:
            while chunk := await file.read(1024 * 1024): # 1MB chunks
                total_size += len(chunk)
                if total_size > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File too large. Maximum allowed size is {max_bytes // (1024 * 1024)} MB.",
                    )
                await out_file.write(chunk)
                
        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty.",
            )
    except HTTPException:
        # Re-raise HTTP exceptions (e.g. 413, 400) after cleaning up DB/file
        db.delete(meeting)
        db.commit()
        if audio_path.exists():
            os.remove(audio_path)
        raise

    except OSError as exc:
        logger.error(
            "Failed to write uploaded file for meeting %d: %s", meeting.id, exc
        )
        # Roll back the DB record so the ID is not orphaned.
        db.delete(meeting)
        db.commit()
        if audio_path.exists():
            os.remove(audio_path)
        raise HTTPException(
            status_code=500,
            detail="Failed to store the uploaded file. Please try again.",
        ) from exc

    logger.info(
        "Meeting %d created. File: %s (%d bytes).",
        meeting.id,
        audio_path,
        total_size,
    )

    # --- Start background processing ---
    # BackgroundTasks runs after the response is sent.
    # run_processing_pipeline creates its own DB session — it must NOT reuse
    # the request session which will be closed before the task runs.
    background_tasks.add_task(
        run_processing_pipeline,
        meeting_id=meeting.id,
        audio_path=str(audio_path.resolve()),
        quality=quality,
    )

    return MeetingUploadResponse(meeting_id=meeting.id, status="pending")


# ---------------------------------------------------------------------------
# Status  (SPEC.md §6.2)
# ---------------------------------------------------------------------------


@router.get("/{meeting_id}/status", response_model=MeetingStatusResponse)
def get_meeting_status(
    meeting_id: int,
    db: Session = Depends(get_db),
) -> MeetingStatusResponse:
    """
    Return the current processing status of a meeting.

    Designed for polling every 2-3 seconds from the frontend.
    Includes error_message only when status == 'failed'.
    """
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found.")

    return MeetingStatusResponse(
        meeting_id=meeting.id,
        status=meeting.status,
        error_message=(meeting.error_message if meeting.status == "failed" else None),
    )


# ---------------------------------------------------------------------------
# Full result  (SPEC.md §6.3)
# ---------------------------------------------------------------------------


@router.get("/{meeting_id}", response_model=MeetingDetailResponse)
def get_meeting(
    meeting_id: int,
    db: Session = Depends(get_db),
) -> MeetingDetailResponse:
    """
    Return the full meeting result including transcript, summary, and verification.

    Fields are None for processing stages that have not yet completed or
    that failed before producing output.
    """
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found.")

    return _meeting_to_detail(meeting)


# ---------------------------------------------------------------------------
# History list  (SPEC.md §6.4)
# ---------------------------------------------------------------------------


@router.get("", response_model=list[MeetingListItem])
def list_meetings(db: Session = Depends(get_db)) -> list[MeetingListItem]:
    """
    Return a lightweight list of all meetings, most recent first.

    Only returns fields needed to render a history list.
    """
    meetings = db.query(Meeting).order_by(Meeting.created_at.desc()).all()
    return [
        MeetingListItem(
            meeting_id=m.id,
            filename=m.filename,
            created_at=m.created_at,
            status=m.status,
        )
        for m in meetings
    ]
