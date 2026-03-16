"""AI processing pipeline for the Tech News Aggregator."""
import logging
import os
import sys
from typing import List, Dict, Any
from datetime import datetime, timedelta

# Add project root to Python path for imports to work
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from langchain_core.prompts import ChatPromptTemplate  # noqa: E402
from langchain_core.output_parsers import JsonOutputParser  # noqa: E402
from langchain_google_genai import ChatGoogleGenerativeAI  # noqa: E402

from config import settings  # noqa: E402
from db.models import Article  # noqa: E402

logger = logging.getLogger(__name__)


def get_llm():
    """
    Get the configured LLM instance.

    Returns:
        Configured LLM instance
    """
    provider = settings.LLM_PROVIDER.lower()

    if provider == "google":
        if not settings.GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY is required for Google provider")
        return ChatGoogleGenerativeAI(
            model="gemini-2.5-flash-lite",
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=0.1,
        )
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


def create_prompt_template():
    """
    Create the prompt template for article analysis.

    Returns:
        ChatPromptTemplate instance
    """
    system_prompt = """You are an AI assistant that analyzes tech news articles. Your task is to:

1. Assign relevant tags from this taxonomy (choose up to 5):
   - AI / Machine Learning
   - Cybersecurity
   - Cloud & Infrastructure
   - Web Development
   - Mobile
   - Open Source
   - Hardware
   - Startups & Business
   - Regulation & Policy
   - Data & Analytics

2. Assign a relevance score from 1-10 based on:
   - Recency (last 24h → higher)
   - Source credibility (tier-1 sources → higher)
   - Topic depth (in-depth > press release > opinion)

Respond ONLY with valid JSON in this exact format:
{{
  "tags": ["tag1", "tag2"],
  "relevance_score": 7
}}

No prose, no markdown, no explanations."""

    human_prompt = """Article Title: {title}
Article Description: {description}

Please analyze this article and provide tags and relevance score."""

    return ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", human_prompt),
    ])


def analyze_article(article: Article) -> Dict[str, Any]:
    """
    Analyze an article using the LLM to generate tags and relevance score.

    Args:
        article: Article object to analyze

    Returns:
        Dictionary with tags and relevance_score
    """
    try:
        llm = get_llm()
        prompt = create_prompt_template()
        parser = JsonOutputParser()

        chain = prompt | llm | parser

        # Prepare input
        description = article.raw_content or article.title
        response = chain.invoke({
            "title": article.title,
            "description": description[:2000],  # Limit description length
        })

        logger.info(f"Analyzed article: {article.title[:50]}...")

        return response

    except Exception as e:
        logger.error(f"Error analyzing article {article.title}: {e}")
        # Return default values on error
        return {"tags": ["General"], "relevance_score": 5}


def process_article(article: Article) -> Article:
    """
    Process a single article through the AI pipeline.

    Args:
        article: Article object to process

    Returns:
        Updated Article object with tags and relevance score
    """
    result = analyze_article(article)

    # Update article with AI results
    article.tags = result.get("tags", ["General"])
    article.relevance_score = result.get("relevance_score", 5)

    return article


def process_batch(articles: List[Article]) -> List[Article]:
    """
    Process multiple articles through the AI pipeline.

    Args:
        articles: List of Article objects to process

    Returns:
        List of processed Article objects
    """
    processed_articles = []

    for article in articles:
        try:
            processed = process_article(article)
            processed_articles.append(processed)
        except Exception as e:
            logger.error(f"Error processing article {article.title}: {e}")
            # Keep original article on error
            processed_articles.append(article)

    logger.info(f"Processed {len(processed_articles)} articles")
    return processed_articles


def is_recent_article(article: Article, hours: int = 24) -> bool:
    """
    Check if an article is recent (within specified hours).

    Args:
        article: Article object to check
        hours: Number of hours to consider as recent

    Returns:
        True if article is recent, False otherwise
    """
    if not article.published_at:
        return False

    time_threshold = datetime.utcnow() - timedelta(hours=hours)
    return article.published_at > time_threshold
