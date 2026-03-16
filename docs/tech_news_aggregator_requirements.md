# Tech News Aggregator  
**System Requirements & Architecture Document**  
Version 1.0  
March 2026

**Stack at a Glance**  
Python 3.11+ • FastAPI • PostgreSQL  
LangChain • Google Generative AI • APScheduler

**CONFIDENTIAL — INTERNAL USE ONLY**

## 1. Project Overview

The Tech News Aggregator is an AI-powered background agent that automatically collects, processes, and stores technology news articles from RSS feeds. It runs locally during development and exposes a REST API for downstream consumers. An LLM-based processing pipeline auto-tags each article and ranks it by relevance before persisting to a PostgreSQL database.

### Core Objectives
- Fetch articles from multiple RSS feeds on a 1-hour schedule
- Process each article through an AI pipeline (tagging + relevance ranking)
- Persist structured results to a PostgreSQL database
- Expose articles via a clean REST API (local → cloud-ready)
- Keep LLM provider swappable via LangChain abstraction

## 2. System Architecture

The system is composed of four loosely coupled components that communicate through the database and a shared config layer.

### 2.1 Component Overview

| Component              | Responsibility                                                                 |
|------------------------|--------------------------------------------------------------------------------|
| RSS Fetcher Agent      | Polls configured RSS feeds, normalises raw entries into article objects        |
| AI Processing Pipeline | Calls LangChain (Google Gemini) to auto-tag and relevance-rank articles        |
| PostgreSQL Database    | Persists articles with deduplication enforced by a unique URL constraint       |
| REST API (FastAPI)     | Serves articles to external consumers via GET endpoints                        |
| Scheduler (APScheduler)| Triggers the full fetch → process → store cycle every 60 minutes               |

### 2.2 Data Flow

The pipeline runs in the following sequence each cycle:

1. **Trigger** — APScheduler fires the job every 60 minutes  
2. **Fetch** — feedparser fetches each RSS URL and returns raw entries  
3. **Normalise** — Fetcher maps raw fields to an internal Article model  
4. **Deduplicate** — DB upsert skips articles whose URL already exists  
5. **AI Process** — LangChain sends article title + description to Gemini  
6. **Tag & Rank** — Model returns JSON: `{ "tags": [...], "relevance_score": 1–10 }`  
7. **Persist** — Final article object saved to PostgreSQL `articles` table  
8. **Serve** — FastAPI responds to GET requests from API clients  

## 3. Technology Stack

| Layer              | Tool / Library                  | Purpose                                          |
|--------------------|----------------------------------|--------------------------------------------------|
| Language           | Python 3.11+                    | Primary development language                     |
| Scheduler          | APScheduler 3.x                 | In-process cron-style job scheduling             |
| RSS Parsing        | feedparser                      | Universal RSS/Atom feed parser                   |
| AI Orchestration   | LangChain                       | LLM abstraction; easy provider swapping          |
| AI Provider (primary) | langchain-google-genai       | Google Gemini via LangChain                      |
| Future providers   | langchain-openai / Ollama       | Swap with one config line change                 |
| Database           | PostgreSQL 15+                  | Relational store for articles                    |
| ORM                | SQLAlchemy 2.x                  | Database models and session management           |
| Migrations         | Alembic                         | Schema version control                           |
| API Framework      | FastAPI                         | Async REST API with auto-generated docs          |
| ASGI Server        | Uvicorn                         | Runs FastAPI locally (and in production)         |
| Config / Secrets   | python-dotenv                   | Loads .env variables into the environment        |
| HTTP Client        | httpx / requests                | Future web scraping HTTP layer                   |

## 4. Project Structure

```
news-aggregator/
├── agent/
│   ├── scheduler.py       # APScheduler setup, fires every 60 min
│   ├── fetcher.py         # RSS feed fetching & normalisation
│   └── processor.py       # LangChain AI tagging + ranking
├── api/
│   ├── main.py            # FastAPI app entry point
│   └── routes/
│       └── articles.py    # GET /articles, GET /articles/{id}
├── db/
│   ├── models.py          # SQLAlchemy ORM models
│   ├── session.py         # DB engine & session factory
│   └── migrations/        # Alembic auto-generated migrations
├── config.py              # Settings class, reads from .env
├── .env                   # Secrets (gitignored)
└── requirements.txt       # Pinned dependencies
```

## 5. Database Schema

### 5.1 `articles` Table

| Column            | Type              | Notes                                           |
|-------------------|-------------------|-------------------------------------------------|
| id                | SERIAL PRIMARY KEY| Auto-incrementing identifier                    |
| title             | TEXT NOT NULL     | Article headline                                |
| url               | TEXT UNIQUE NOT NULL | Source URL — deduplication key              |
| source            | VARCHAR(255)      | Feed name (e.g. TechCrunch, HN)                 |
| published_at      | TIMESTAMPTZ       | Original publication timestamp                  |
| raw_content       | TEXT              | Full description / summary from RSS             |
| tags              | TEXT[]            | AI-generated category tags (array)              |
| relevance_score   | SMALLINT          | AI-assigned score 1–10                          |
| created_at        | TIMESTAMPTZ       | Row insertion timestamp (default NOW())         |

**Key constraint:** `UNIQUE(url)` + `ON CONFLICT DO NOTHING` upsert strategy

### 5.2 `rss_sources` Table

| Column            | Type              | Notes                                           |
|-------------------|-------------------|-------------------------------------------------|
| id                | SERIAL PRIMARY KEY|                                                 |
| name              | VARCHAR(255)      | Human-readable feed name                        |
| url               | TEXT UNIQUE NOT NULL | RSS/Atom feed URL                           |
| is_active         | BOOLEAN           | Enable/disable without deleting                 |
| last_fetched_at   | TIMESTAMPTZ       | Timestamp of most recent successful fetch       |

## 6. REST API Specification

### 6.1 `GET /articles`

Returns a paginated list of processed articles, newest first.

**Query Parameters**

| Parameter   | Description                                          | Default    |
|-------------|------------------------------------------------------|------------|
| ?tag=ai     | Filter articles by a specific tag (case-insensitive) | —          |
| ?sort=relevance | Sort by relevance_score descending instead of date | —       |
| ?page=1     | Page number                                          | 1          |
| ?limit=20   | Results per page (max: 100)                          | 20         |

**Example Response**

```json
{
  "total": 842,
  "page": 1,
  "limit": 20,
  "articles": [
    {
      "id": 1,
      "title": "Google releases Gemini 2.0",
      "url": "https://...",
      "source": "TechCrunch",
      "published_at": "2026-03-15T10:00:00Z",
      "tags": ["AI", "Google", "LLM"],
      "relevance_score": 9
    }
  ]
}
```

### 6.2 `GET /articles/{id}`

Returns full detail including `raw_content`.

## 7. AI Processing Pipeline

### 7.1 LangChain Provider Configuration

| LLM_PROVIDER value | Loaded LangChain class             |
|--------------------|-------------------------------------|
| google (default)   | ChatGoogleGenerativeAI (Gemini 1.5 Flash) |
| openai             | ChatOpenAI (GPT-4o-mini)            |
| ollama             | ChatOllama (runs fully local)       |

### 7.2 Tagging

**Taxonomy (up to 5 tags)**  
AI / Machine Learning, Cybersecurity, Cloud & Infrastructure, Web Development, Mobile, Open Source, Hardware, Startups & Business, Regulation & Policy, Data & Analytics

### 7.3 Relevance Ranking (1–10)

Weighed signals:
- Recency (last 24h → higher)
- Source credibility (tier-1 sources → higher)
- Topic depth (in-depth > press release > opinion)

### 7.4 Structured Output Strategy

Strict system prompt:  
`"Respond ONLY with valid JSON. No prose, no markdown."`

## 8. Environment & Configuration

### 8.1 Required Environment Variables (.env)

```
DATABASE_URL=postgresql://user:password@localhost:5432/newsdb
GOOGLE_API_KEY=your-google-api-key
LLM_PROVIDER=google          # or openai / ollama
FETCH_INTERVAL_MINUTES=60
LOG_LEVEL=INFO
```

### 8.2 RSS Feed Sources (Initial)

- Hacker News (Top): https://hnrss.org/frontpage
- TechCrunch: https://techcrunch.com/feed/
- Ars Technica: https://feeds.arstechnica.com/arstechnica/index
- The Verge: https://www.theverge.com/rss/index.xml
- MIT Technology Review: https://www.technologyreview.com/feed/
