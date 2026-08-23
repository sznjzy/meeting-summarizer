"""
backend/app/schemas.py

Pydantic models that define the shapes of API request and response bodies.

These are the contracts between the backend and the frontend.
ORM models (models.py) are never returned directly from routes.
"""

from datetime import datetime

from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Shared / primitive types
# ---------------------------------------------------------------------------


class TranscriptSegment(BaseModel):
    """One timestamped segment from faster-whisper."""

    start: float
    end: float
    text: str
    avg_logprob: float


class ActionItem(BaseModel):
    """A single action item extracted by the LLM."""

    task: str
    owner: str | None = None
    due_date: str | None = None


class SummaryResult(BaseModel):
    """Structured summary produced by the LLM (SPEC.md §12)."""

    meeting_title: str
    key_discussion_points: list[str] = []
    decisions: list[str]
    action_items: list[ActionItem]
    open_questions: list[str]

    # High-quality only fields (null when quality='fast')
    sentiment: str | None = None          # e.g. "constructive", "tense", "neutral"
    meeting_type: str | None = None       # e.g. "planning", "status update", "retrospective"
    next_steps: list[str] | None = None   # broader follow-ups beyond assigned action items
    topics: list[str] | None = None       # high-level themes/keywords


class FlaggedItem(BaseModel):
    """A single verification finding from the grounding pass (SPEC.md §16)."""

    item: str
    reason: str


class VerificationResult(BaseModel):
    """Result of the grounding / verification LLM pass."""

    fully_grounded: bool
    flagged_items: list[FlaggedItem]


# ---------------------------------------------------------------------------
# Upload response
# ---------------------------------------------------------------------------


class MeetingUploadResponse(BaseModel):
    """Returned immediately after a successful upload (SPEC.md §6.1)."""

    meeting_id: int
    status: str


# ---------------------------------------------------------------------------
# Status response
# ---------------------------------------------------------------------------


class MeetingStatusResponse(BaseModel):
    """
    Returned by GET /api/meetings/{id}/status (SPEC.md §6.2).
    error_message is only present when status == 'failed'.
    """

    meeting_id: int
    status: str
    error_message: str | None = None


# ---------------------------------------------------------------------------
# Full meeting result
# ---------------------------------------------------------------------------


class MeetingDetailResponse(BaseModel):
    """
    Full result returned by GET /api/meetings/{id} (SPEC.md §6.3).
    Fields are None until the relevant processing stage completes.
    """

    meeting_id: int
    filename: str
    status: str
    created_at: datetime
    processing_started_at: datetime | None = None
    processing_completed_at: datetime | None = None

    # Transcription
    transcript_text: str | None = None
    transcript_segments: list[TranscriptSegment] | None = None
    detected_language: str | None = None
    language_probability: float | None = None
    low_confidence_segments: list[TranscriptSegment] | None = None

    # LLM results
    summary: SummaryResult | None = None
    verification: VerificationResult | None = None
    llm_provider_used: str | None = None

    # Error
    error_message: str | None = None


# ---------------------------------------------------------------------------
# Meeting list item (lightweight, for history)
# ---------------------------------------------------------------------------


class MeetingListItem(BaseModel):
    """
    Lightweight record returned by GET /api/meetings (SPEC.md §6.4).
    Only the fields needed to render a history list.
    """

    meeting_id: int
    filename: str
    created_at: datetime
    status: str
