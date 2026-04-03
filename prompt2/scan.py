from fastapi import APIRouter, HTTPException, Query
from app.models.schemas import ScanRequest, ScanSummary, Opportunity, Status
from app.services.scanner import run_scan
from app.services.database import (
    list_opportunities, get_opportunity, update_status
)
from app.services.timeline import generate_timeline, render_timeline_text
from app.services.alerts import get_deadline_alert_messages
from app.services.calendar import check_calendar_available

router = APIRouter(prefix="/scan", tags=["opportunities"])


# ── Scan ──────────────────────────────────────────────────────────────────────

@router.post("/run", response_model=ScanSummary)
async def run(request: ScanRequest = ScanRequest()):
    """
    Run a full opportunity scan across all sources.

    Optional body overrides:
    ```json
    {
      "sources": ["devfolio", "mlh"],
      "dry_run": true,
      "profile": {
        "skills": ["Python", "React"],
        "roles": ["Software Engineer"],
        "experience_years": 2
      }
    }
    ```
    Available sources: devfolio, unstop, mlh, yc, community
    """
    return await run_scan(request)


# ── Opportunities ─────────────────────────────────────────────────────────────

@router.get("/opportunities")
async def opportunities(
    status:       str | None = None,
    type:         str | None = None,
    min_priority: int = Query(0, ge=0, le=100),
    limit:        int = Query(50, le=200),
):
    """
    List opportunities with optional filters.
    status: new | saved | applied | ignored | calendar
    type:   hackathon | competition | hiring_drive | internship | startup_role
    """
    return await list_opportunities(status=status, opp_type=type,
                                    min_priority=min_priority, limit=limit)


@router.get("/opportunities/{opp_id}")
async def opportunity_detail(opp_id: int):
    data = await get_opportunity(opp_id)
    if not data:
        raise HTTPException(404, "Opportunity not found")
    return data


@router.patch("/opportunities/{opp_id}/status")
async def set_status(opp_id: int, status: str):
    """Update status: new → saved / applied / ignored / calendar"""
    valid = {s.value for s in Status}
    if status not in valid:
        raise HTTPException(400, f"status must be one of {valid}")
    await update_status(opp_id, status)
    return {"id": opp_id, "status": status}


# ── Timeline ──────────────────────────────────────────────────────────────────

@router.get("/timeline")
async def timeline(
    min_priority: int = Query(0, ge=0, le=100),
    format: str = Query("json", regex="^(json|text)$"),
):
    """
    Get all opportunities as a weekly timeline.
    format=text returns a pretty-printed string (good for CLI).
    """
    rows = await list_opportunities(min_priority=min_priority, limit=200)
    # Re-hydrate into Opportunity objects for the timeline generator
    from app.models.schemas import Opportunity as OppModel
    import json as _json
    opps = []
    for r in rows:
        try:
            full = await get_opportunity(r["id"])
            if full:
                opps.append(OppModel(**full))
        except Exception:
            pass

    tl = generate_timeline(opps)
    if format == "text":
        return {"timeline": render_timeline_text(tl)}
    return tl


# ── Alerts ────────────────────────────────────────────────────────────────────

@router.get("/alerts")
async def alerts():
    """Return smart alert messages for near-deadline opportunities."""
    messages = await get_deadline_alert_messages()
    return {"count": len(messages), "alerts": messages}


# ── Health ────────────────────────────────────────────────────────────────────

@router.get("/health")
async def health():
    calendar_ok = check_calendar_available()
    return {
        "status": "ok",
        "calendar": "connected" if calendar_ok else "not configured (see README)",
    }
