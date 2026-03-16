"""Configuration settings for the Tech News Aggregator."""
from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    DATABASE_URL: str = "postgresql://postgres:1234@localhost:5432/newsdb"

    # AI Provider
    GOOGLE_API_KEY: Optional[str] = None
    LLM_PROVIDER: str = "google"  # google, openai, ollama

    # Scheduler
    FETCH_INTERVAL_MINUTES: int = 60

    # RSS Feed URLs - Comma-separated list of RSS feed URLs
    RSS_FEED_URLS: str = "https://hnrss.org/frontpage,https://techcrunch.com/feed/,https://feeds.arstechnica.com/arstechnica/index"

    # Logging
    LOG_LEVEL: str = "INFO"

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    @property
    def rss_feed_url_list(self) -> List[str]:
        """Parse RSS feed URLs from comma-separated string."""
        if not self.RSS_FEED_URLS:
            return []
        return [url.strip() for url in self.RSS_FEED_URLS.split(",") if url.strip()]

    class Config:
        """Pydantic config for environment variable loading."""

        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()
