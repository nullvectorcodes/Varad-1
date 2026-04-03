# Cold Outreach System — MVP

Full pipeline: scrape company → extract keywords → match skills → generate email via Ollama.

## Setup

```bash
pip install -r requirements.txt
```

Make sure Ollama is running locally:
```bash
ollama pull llama3
ollama serve
```

## Run

```bash
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

## Pipeline

```
POST /pipeline/run
  → scrape company URL
  → extract tech stack & hiring signals
  → match against your skills/projects
  → generate personalized email via Ollama
  → store result in SQLite
  → return full result
```

## Environment

Copy `.env.example` to `.env` and fill in values.
