"""Pytest configuration and fixtures for the Tech News Aggregator."""
import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from typing import Generator

# Set test environment variables
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["LOG_LEVEL"] = "ERROR"
os.environ["FETCH_INTERVAL_MINUTES"] = "60"

from api.main import app
from db.models import Base
from db.session import get_db


# Test database engine
test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


# Import TestClient - use starlette TestClient
from starlette.testclient import TestClient  # noqa: E402


def override_get_db() -> Generator:
    """Override get_db dependency for testing."""
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Override the get_db dependency
app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    """Create database tables for testing."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def db_session():
    """Create a new database session for each test."""
    connection = test_engine.connect()
    transaction = connection.begin()
    session = TestSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with overridden database dependency."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_article_data():
    """Sample article data for testing."""
    from datetime import datetime
    return {
        "title": "Test Article Title",
        "url": "https://example.com/article/1",
        "source": "Test Source",
        "published_at": datetime.fromisoformat("2026-03-15T10:00:00"),
        "raw_content": "This is the raw content of the test article.",
        "tags": ["AI", "Technology"],
        "relevance_score": 8,
    }


@pytest.fixture
def sample_rss_source_data():
    """Sample RSS source data for testing."""
    return {
        "name": "Test RSS Feed",
        "url": "https://example.com/feed.xml",
        "is_active": True,
    }
