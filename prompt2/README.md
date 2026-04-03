# Opportunity Intelligence System

Automated scanner for hackathons, internships, hiring drives, and startup roles.
Scores relevance, syncs deadlines to Google Calendar, and sends smart alerts.

## Setup

```bash
pip install -r requirements.txt
```

## Google Calendar Setup (one-time)

1. Go to https://console.cloud.google.com
2. Create a project → Enable **Google Calendar API**
3. Create credentials → **OAuth 2.0 Client ID** → Desktop app
4. Download `credentials.json` → place in project root
5. First run will open a browser to authorize → saves `token.json`

## Configuration

```bash
cp .env.example .env
# Fill in your profile (skills, roles) and alert preferences
```

## Run

```bash
# Start the API server
uvicorn app.main:app --reload

# Or run a one-shot scan from the CLI
python scan.py

# Schedule scans (add to crontab)
# 0 */6 * * * cd /path/to/project && python scan.py
```

API docs: http://localhost:8000/docs

## Pipeline

```
POST /scan/run
  → scrape Devfolio, Unstop, MLH, startup boards
  → classify each opportunity (hackathon / internship / hiring / startup)
  → score priority (brand value + skill match + deadline urgency)
  → store in SQLite
  → sync high-priority items to Google Calendar
  → return summary
```
