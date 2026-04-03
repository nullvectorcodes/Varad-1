from pydantic import BaseModel, HttpUrl
from typing import Optional
from datetime import datetime


# ── Input ────────────────────────────────────────────────────────────────────

class UserProfile(BaseModel):
    """Your skills and projects — used for matching."""
    name: str
    role: str
    skills: list[str]           # e.g. ["Python", "FastAPI", "React", "PostgreSQL"]
    projects: list[dict]        # [{name, description, tech_stack: []}]
    experience_years: int = 0
    extra_context: str = ""     # anything extra to inject into the email prompt


class PipelineRequest(BaseModel):
    company_url: str
    profile: UserProfile
    use_playwright: bool = False  # set True for JS-heavy sites


# ── Intermediate ──────────────────────────────────────────────────────────────

class ScrapedCompany(BaseModel):
    url: str
    company_name: str
    raw_text: str
    page_title: str = ""
    careers_url: Optional[str] = None


class CompanyIntel(BaseModel):
    company_name: str
    tech_stack: list[str]
    hiring_signals: list[str]   # job titles, open roles, etc.
    company_type: str           # "startup" | "MNC" | "unknown"
    domain: str                 # e.g. "fintech", "devtools", "saas"
    summary: str                # 1–2 sentence company summary


class MatchResult(BaseModel):
    match_score: int            # 0–100
    matched_skills: list[str]
    matched_projects: list[dict]
    unmatched_requirements: list[str]
    selection_probability: str  # "High" | "Medium" | "Low"
    reasoning: str


# ── Output ────────────────────────────────────────────────────────────────────

class GeneratedEmail(BaseModel):
    subject: str
    body: str
    word_count: int


class PipelineResult(BaseModel):
    id: Optional[int] = None
    company_url: str
    company_intel: CompanyIntel
    match: MatchResult
    email: GeneratedEmail
    status: str = "draft"       # draft | sent | replied
    created_at: datetime = datetime.utcnow()
