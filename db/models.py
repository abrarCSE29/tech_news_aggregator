"""Database models for the Tech News Aggregator."""

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Boolean,
    DateTime,
    UniqueConstraint,
    TypeDecorator,
    JSON,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import declarative_base
from sqlalchemy.dialects.postgresql import ARRAY
import json
from typing import List, Optional

Base = declarative_base()


class StringArray(TypeDecorator):
    """Custom type for storing arrays as JSON strings in both SQLite and PostgreSQL."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: Optional[List[str]], dialect):
        """Serialize list to JSON string for database storage."""
        if value is None:
            return None
        # Always serialize as JSON for both databases since we're using TEXT column
        return json.dumps(value)

    def process_result_value(self, value, dialect):
        """Deserialize JSON string from database to Python list."""
        if value is None:
            return None
        # Always deserialize from JSON for both databases
        try:
            parsed = json.loads(value)
            # If it's a dict (invalid format), convert values to list
            if isinstance(parsed, dict):
                # Handle case where AI generated {"tag1", "tag2"} instead of ["tag1", "tag2"]
                # This is actually invalid JSON but we can extract the keys
                return list(parsed.keys()) if parsed else []
            return parsed if isinstance(parsed, list) else []
        except (TypeError, json.JSONDecodeError):
            # Try to fix malformed JSON like {"tag1", "tag2"}
            try:
                # Remove braces and split by comma
                cleaned = value.strip("{}")
                if cleaned:
                    # Split by comma and strip quotes
                    tags = [tag.strip().strip('"') for tag in cleaned.split(",")]
                    return tags
            except:
                pass
            return []


class Article(Base):
    """Article model for storing news articles."""

    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(Text, nullable=False)
    url = Column(Text, nullable=False, unique=True)
    source = Column(String(255))
    published_at = Column(DateTime)
    raw_content = Column(Text)
    tags = Column(StringArray)  # Custom type that works with both SQLite and PostgreSQL
    relevance_score = Column(Integer)
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (UniqueConstraint("url", name="unique_article_url"),)

    def __repr__(self) -> str:
        return f"<Article(id={self.id}, title='{self.title[:50]}...')>"


class RSSSource(Base):
    """RSS source model for storing feed configurations."""

    __tablename__ = "rss_sources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    url = Column(Text, nullable=False, unique=True)
    is_active = Column(Boolean, default=True)
    last_fetched_at = Column(DateTime)

    __table_args__ = (UniqueConstraint("url", name="unique_source_url"),)

    def __repr__(self) -> str:
        return f"<RSSSource(id={self.id}, name='{self.name}')>"
