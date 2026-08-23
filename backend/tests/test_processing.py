import pytest
import asyncio
from unittest.mock import patch, MagicMock
from app.processing import run_processing_pipeline
from app.models import Meeting
from app.db import Base, get_db
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.transcription import TranscriptionError

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

@pytest.fixture
def db_session():
    db = TestingSessionLocal()
    yield db
    db.close()
    # clean up
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

@patch("app.processing.SessionLocal")
@patch("app.processing.transcribe")
@patch("app.llm.generate_summary")
@patch("app.llm.verify_summary")
@pytest.mark.asyncio
async def test_run_processing_pipeline_success(
    mock_verify, mock_summary, mock_transcribe, mock_session, db_session
):
    # Setup mock DB session factory to return a new testing session
    mock_session.side_effect = TestingSessionLocal
    
    # Create meeting
    meeting = Meeting(filename="test.mp3", status="pending")
    db_session.add(meeting)
    db_session.commit()
    db_session.refresh(meeting)
    
    # Setup mocks
    mock_transcribe.return_value = {
        "transcript_text": "Hello world",
        "segments": [],
        "detected_language": "en",
        "language_probability": 0.99,
        "low_confidence_segments": []
    }
    
    mock_summary.return_value = ({"meeting_title": "Test", "decisions": [], "action_items": [], "open_questions": []}, "mock_provider")
    mock_verify.return_value = ({"fully_grounded": True, "flagged_items": []}, "mock_provider")
    
    await run_processing_pipeline(meeting.id, "fake_path.mp3", "fast")
    
    # Query with a new session since the pipeline closes its session
    db2 = TestingSessionLocal()
    updated_meeting = db2.get(Meeting, meeting.id)
    
    assert updated_meeting.status == "done"
    assert updated_meeting.transcript_text == "Hello world"
    assert updated_meeting.llm_provider_used == "mock_provider"
    db2.close()

@patch("app.processing.SessionLocal")
@patch("app.processing.transcribe")
@pytest.mark.asyncio
async def test_run_processing_pipeline_transcription_failure(
    mock_transcribe, mock_session, db_session
):
    mock_session.side_effect = TestingSessionLocal
    
    meeting = Meeting(filename="fail.mp3", status="pending")
    db_session.add(meeting)
    db_session.commit()
    db_session.refresh(meeting)
    
    mock_transcribe.side_effect = TranscriptionError("Bad audio")
    
    await run_processing_pipeline(meeting.id, "fake_path.mp3", "fast")
    
    db2 = TestingSessionLocal()
    updated_meeting = db2.get(Meeting, meeting.id)
    
    assert updated_meeting.status == "failed"
    assert "Bad audio" in updated_meeting.error_message
    db2.close()
