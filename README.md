# Job Search Agent

A local-first job-search assistant built with FastAPI, SQLAlchemy, Streamlit, and selectable AI providers.

## Features

- Resume upload: PDF and DOCX only, maximum 5 MB
- Resume skill extraction and job-match scoring
- Job search with JobSpy
- Application status tracking
- Streaming AI cover letters
- AI provider selection: Gemini, OpenAI, Anthropic, Groq, and Ollama
- Local session-only API key handling
- Docker Compose support

## Requirements

- Python 3.12+
- Optional: Ollama for local AI generation
- An API key for Gemini, OpenAI, Anthropic, or Groq if using a cloud provider

## Setup

```powershell
cd R:\python-projects\job-search-agent-python

python -m venv .venv
.venv\Scripts\Activate.ps1

pip install --upgrade pip
pip install -r requirements.txt

Copy-Item .env.example .env
```

## Run locally

Terminal 1:

```powershell
uvicorn app.main:app --reload
```

Terminal 2:

```powershell
streamlit run frontend/app.py
```

Open:

- Dashboard: http://localhost:8501
- API docs: http://localhost:8000/docs
- Health check: http://localhost:8000/api/health

## Run checks

```powershell
ruff check .
pytest
mypy app frontend
```

## Docker

```powershell
docker compose up --build
```

## Security note

This local-first version keeps an AI API key only in Streamlit session memory. It does not save API keys in SQLite.

Before deploying for multiple users, add authentication, per-user records, encrypted API key storage, HTTPS, rate limiting, PostgreSQL, object storage for resumes, migrations, and audit logging.