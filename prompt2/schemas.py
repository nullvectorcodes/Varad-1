from pydantic import BaseModel, HttpUrl
from typing import Optional
from datetime import datetime
from enum import Enum


class OpportunityType(str, Enum):
    hackathon   = "hackathon"
    competition = "competition"
    hiring_drive = "hiring_drive"
    internship  = "internship"
    ppo         = "ppo"
    startup_role = "startup_role"
    unknown     = "unknown"


class Priority(str, Enum):
    high   = "High"
    medium = "Medium"
    low    = "Low"


class Status(str, Enum):
    new      = "new"
    saved    = "saved"
    applied  = "applied"
    ignored  = "ignored"
    calendar = "calendar"   # synced to Google Calendar


# ── Core opportunity model ────────────────────────────────────────────────────

class Opportunity(BaseModel):
    id: Optional[int] = None

    # Identity
    title: str
    source: str                         # "devfolio" | "unstop" | "mlh" | etc.
    url: str
    description: str = ""

    # Classification
    type: OpportunityType = OpportunityType.unknown
    company: str = ""
    company_type: str = ""              # "MNC" | "funded_startup" | "startup" | "unknown"
    domain: str = ""                    # "fintech" | "devtools" | etc.

    # Dates
    deadline: Optional[datetime] = None
    event_start: Optional[datetime] = None
    days_until_deadline: Optional[int] = None

    # Scoring
    priority_score: int = 0             # 0–100
    priority: Priority = Priority.low
    skill_match_score: int = 0          # 0–100
    matched_skills: list[str] = []
    selection_value: str = ""           # "Strong" | "Good" | "Moderate" | "Low"

    # Rewards / metadata
    prize: str = ""
    eligibility: str = ""
    hiring_potential: bool = False
    tags: list[str] = []

    # Tracking
    status: Status = Status.new
    calendar_event_id: Optional[str] = None
    first_seen: datetime = datetime.utcnow()
    fingerprint: str = ""               # dedup hash


class UserProfile(BaseModel):
    skills: list[str]
    roles: list[str]
    experience_years: int = 0


class ScanRequest(BaseModel):
    profile: Optional[UserProfile] = None   # overrides .env profile if provided
    sources: list[str] = []                 # empty = all sources
    dry_run: bool = False                   # skip calendar sync


class ScanSummary(BaseModel):
    total_found: int
    new_this_scan: int
    high_priority: int
    calendar_synced: int
    alerts: list[str]
    opportunities: list[Opportunity]
