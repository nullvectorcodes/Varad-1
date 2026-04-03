"""
Classifies raw opportunities and assigns a priority score (0–100).

Score breakdown:
  Skill match      → up to 35 pts
  Brand / funding  → up to 20 pts
  Deadline urgency → up to 20 pts
  Hiring potential → up to 15 pts
  Type bonus       → up to 10 pts
"""
from datetime import datetime
from app.models.schemas import Opportunity, OpportunityType, Priority, UserProfile


# ── Brand / company quality signals ──────────────────────────────────────────

MNC_KEYWORDS = [
    "google", "microsoft", "amazon", "meta", "apple", "netflix", "uber",
    "stripe", "airbnb", "twitter", "salesforce", "oracle", "ibm", "intel",
    "qualcomm", "goldman sachs", "morgan stanley", "jpmorgan", "mckinsey",
    "deloitte", "infosys", "tcs", "wipro", "accenture",
]
FUNDED_SIGNALS = ["series a", "series b", "series c", "yc", "y combinator",
                  "techstars", "sequoia", "a16z", "tiger global", "$", "mn", "funded"]


# ── Type bonus table ──────────────────────────────────────────────────────────

TYPE_BONUS = {
    OpportunityType.hackathon:    8,
    OpportunityType.competition:  5,
    OpportunityType.hiring_drive: 10,
    OpportunityType.internship:   10,
    OpportunityType.ppo:          10,
    OpportunityType.startup_role: 8,
    OpportunityType.unknown:      0,
}

SELECTION_VALUE_LABELS = {
    range(75, 101): "Strong",
    range(50, 75):  "Good",
    range(30, 50):  "Moderate",
    range(0, 30):   "Low",
}


def _normalize(s: str) -> str:
    return s.lower().strip()


def _skill_match(opp: Opportunity, profile: UserProfile) -> tuple[int, list[str]]:
    """Return (score 0-35, matched_skills)."""
    text = _normalize(f"{opp.title} {opp.description} {opp.company}")
    matched = [s for s in profile.skills if _normalize(s) in text]
    if not profile.skills:
        return 15, []
    ratio = len(matched) / len(profile.skills)
    return int(ratio * 35), matched


def _brand_score(opp: Opportunity) -> tuple[int, str]:
    """Return (score 0-20, company_type)."""
    text = _normalize(f"{opp.title} {opp.description} {opp.company}")
    if any(m in text for m in MNC_KEYWORDS):
        return 20, "MNC"
    if any(f in text for f in FUNDED_SIGNALS):
        return 14, "funded_startup"
    if opp.source in ("yc_startups",):
        return 10, "startup"
    return 5, "startup"


def _urgency_score(days_left: int | None) -> int:
    """Return 0-20 based on deadline proximity."""
    if days_left is None:
        return 5
    if days_left < 0:
        return 0     # expired
    if days_left <= 2:
        return 20
    if days_left <= 5:
        return 16
    if days_left <= 10:
        return 12
    if days_left <= 21:
        return 8
    return 4


def _hiring_bonus(opp: Opportunity) -> int:
    return 15 if opp.hiring_potential else 0


def _selection_value_label(score: int) -> str:
    for r, label in SELECTION_VALUE_LABELS.items():
        if score in r:
            return label
    return "Low"


def _infer_type(opp: Opportunity) -> OpportunityType:
    """Re-classify based on title/description if type is unknown."""
    text = _normalize(f"{opp.title} {opp.description}")
    if any(k in text for k in ["hackathon", "hack", "buildathon"]):
        return OpportunityType.hackathon
    if any(k in text for k in ["competition", "contest", "challenge", "olympiad"]):
        return OpportunityType.competition
    if any(k in text for k in ["hiring drive", "recruitment drive", "campus drive"]):
        return OpportunityType.hiring_drive
    if any(k in text for k in ["internship", "intern ", "ppo", "stipend"]):
        return OpportunityType.internship
    if any(k in text for k in ["job", "role", "engineer", "developer", "analyst"]):
        return OpportunityType.startup_role
    return opp.type


def classify_and_score(opp: Opportunity, profile: UserProfile) -> Opportunity:
    # Re-infer type if needed
    if opp.type == OpportunityType.unknown:
        opp.type = _infer_type(opp)

    skill_pts, matched = _skill_match(opp, profile)
    brand_pts, company_type = _brand_score(opp)
    urgency_pts  = _urgency_score(opp.days_until_deadline)
    hiring_pts   = _hiring_bonus(opp)
    type_pts     = TYPE_BONUS.get(opp.type, 0)

    total = min(skill_pts + brand_pts + urgency_pts + hiring_pts + type_pts, 100)

    opp.skill_match_score = int((skill_pts / 35) * 100) if skill_pts else 0
    opp.matched_skills    = matched
    opp.company_type      = opp.company_type or company_type
    opp.priority_score    = total
    opp.selection_value   = _selection_value_label(total)

    if total >= 65:
        opp.priority = Priority.high
    elif total >= 40:
        opp.priority = Priority.medium
    else:
        opp.priority = Priority.low

    return opp
