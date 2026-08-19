"""
backend/app/models.py

SQLAlchemy ORM model for the Meeting table.

A single table is used as specified in SPEC.md §11.
All fields listed in the spec are defined here.
JSON columns (segments, summary, verification) are stored as TEXT
and serialised/deserialised in the application layer.
"""

import json
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import validates

from app.db import Base


class Meeting(Base):
    """
    Represents a single uploaded meeting and all processing results.

    Status lifecycle (SPEC.md §6.2):
        pending → transcribing → summarizing → verifying → done
                                                         ↘ failed (at any stage)
    """

    __tablename__ = "meetings"

    # --- Identity ---
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)

    # --- Processing state ---
    status = Column(String, nullable=False, default="pending")
    error_message = Column(Text, nullable=True)

    # --- Timestamps ---
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    processing_started_at = Column(DateTime(timezone=True), nullable=True)
    processing_completed_at = Column(DateTime(timezone=True), nullable=True)

    # --- Transcription results ---
    transcript_text = Column(Text, nullable=True)
    # JSON: list of {start, end, text, avg_logprob} dicts
    transcript_segments = Column(Text, nullable=True)
    detected_language = Column(String, nullable=True)
    language_probability = Column(Float, nullable=True)
    # JSON: list of segment dicts where avg_logprob < threshold
    low_confidence_segments = Column(Text, nullable=True)

    # --- LLM results ---
    # JSON: {meeting_title, decisions, action_items, open_questions}
    summary_json = Column(Text, nullable=True)
    # JSON: {fully_grounded, flagged_items}
    verification_notes = Column(Text, nullable=True)
    llm_provider_used = Column(String, nullable=True)

    # --- Optional ---
    # SHA-256 of the uploaded file. Populated if deduplication is implemented.
    file_hash = Column(String, nullable=True, index=True)

    # ------------------------------------------------------------------
    # Convenience helpers — keep JSON encoding/decoding out of route code
    # ------------------------------------------------------------------

    def set_transcript_segments(self, segments: list) -> None:
        self.transcript_segments = json.dumps(segments)

    def get_transcript_segments(self) -> list:
        if self.transcript_segments is None:
            return []
        return json.loads(self.transcript_segments)

    def set_low_confidence_segments(self, segments: list) -> None:
        self.low_confidence_segments = json.dumps(segments)

    def get_low_confidence_segments(self) -> list:
        if self.low_confidence_segments is None:
            return []
        return json.loads(self.low_confidence_segments)

    def set_summary(self, summary: dict) -> None:
        self.summary_json = json.dumps(summary)

    def get_summary(self) -> dict | None:
        if self.summary_json is None:
            return None
        return json.loads(self.summary_json)

    def set_verification(self, verification: dict) -> None:
        self.verification_notes = json.dumps(verification)

    def get_verification(self) -> dict | None:
        if self.verification_notes is None:
            return None
        return json.loads(self.verification_notes)

    @validates("status")
    def validate_status(self, key, value):
        allowed = {
            "pending",
            "transcribing",
            "summarizing",
            "verifying",
            "done",
            "failed",
        }
        if value not in allowed:
            raise ValueError(f"Invalid status '{value}'. Must be one of: {allowed}")
        return value

    def __repr__(self) -> str:
        return (
            f"<Meeting id={self.id} filename={self.filename!r} status={self.status!r}>"
        )
