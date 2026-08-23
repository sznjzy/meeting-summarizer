"""
backend/app/db.py

SQLAlchemy setup: engine, session factory, and declarative base.

All database interaction in the application goes through `SessionLocal`.
The `Base` class is imported by models.py to register ORM models.

Usage:
    from app.db import get_db
    # In a FastAPI route:
    def my_route(db: Session = Depends(get_db)):
        ...
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

# SQLite with check_same_thread disabled because FastAPI can serve requests
# from multiple threads. SQLAlchemy manages connection safety at the session level.
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False, "timeout": 15},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    FastAPI dependency that yields a database session and ensures it is
    closed after the request completes, even if an exception is raised.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables() -> None:
    """
    Create all database tables defined via the ORM Base.
    Called once at application startup.
    """
    Base.metadata.create_all(bind=engine)
