import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import io

from app.main import app
from app.db import Base, get_db

# Setup in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_upload_empty_file():
    response = client.post(
        "/api/meetings/upload",
        files={"file": ("test.mp3", b"", "audio/mpeg")},
        data={"quality": "fast"}
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"]

def test_upload_invalid_extension():
    response = client.post(
        "/api/meetings/upload",
        files={"file": ("test.txt", b"hello world", "text/plain")},
        data={"quality": "fast"}
    )
    assert response.status_code == 400
    assert "supported audio file" in response.json()["detail"]

def test_get_meeting_status():
    response = client.get("/api/meetings/999/status")
    assert response.status_code == 404
