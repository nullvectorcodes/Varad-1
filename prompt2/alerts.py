"""
Smart alert engine.
Produces human-readable alert strings for:
  - New high-value opportunities
  - Approaching deadlines
  - Matched hiring drives
"""
from datetime import datetime
from app.models.schemas import Opportunity, Priority
from app.services.database import get_deadline_alerts
from app.config import get_settings

settings = get_settings()


def format_alert(opp: Opportunity, reason: str = "new") -> str:
    emoji = {"High": "🔴", "Medium": "🟡", "Low": "⚪"}.get(opp.priority.value, "")
    days  = f"{opp.days_until_deadline}d left" if opp.days_until_deadline is not None else "no deadline"
    company = f" @ {opp.company}" if opp.company else ""

    if reason == "deadline":
        return (
            f"⏰ Deadline approaching: {opp.title}{company}\n"
            f"   {emoji} {opp.priority.value} priority · {days} · {opp.url}"
        )
    if reason == "hiring":
        return (
            f"💼 Hiring opportunity: {opp.title}{company}\n"
            f"   {emoji} Match: {opp.selection_value} · {days} · {opp.url}"
        )
    # default: new
    return (
        f"✨ New opportunity: {opp.title}{company}\n"
        f"   Type: {opp.type.value.replace('_', ' ')} · {emoji} {opp.priority.value} · {days}\n"
        f"   {opp.url}"
    )


def generate_scan_alerts(
    new_opps: list[Opportunity],
    min_priority: Priority = Priority.medium,
) -> list[str]:
    """Generate alert strings from a freshly scanned batch."""
    alerts = []
    priority_order = {Priority.high: 0, Priority.medium: 1, Priority.low: 2}
    min_level = priority_order[min_priority]

    for opp in sorted(new_opps, key=lambda o: o.priority_score, reverse=True):
        if priority_order.get(opp.priority, 2) > min_level:
            continue

        reason = "new"
        if opp.hiring_potential:
            reason = "hiring"
        if opp.days_until_deadline is not None and opp.days_until_deadline <= settings.deadline_alert_days:
            reason = "deadline"

        alerts.append(format_alert(opp, reason))

    return alerts


async def get_deadline_alert_messages() -> list[str]:
    """Pull near-deadline opps from DB and format as alert strings."""
    rows = await get_deadline_alerts(settings.deadline_alert_days)
    messages = []
    for r in rows:
        days = r.get("days_until_deadline", "?")
        prio = r.get("priority", "")
        emoji = {"High": "🔴", "Medium": "🟡"}.get(prio, "🟡")
        messages.append(
            f"⏰ {emoji} Deadline in {days}d: {r['title']}\n"
            f"   {r.get('type', '')} · {r.get('url', '')}"
        )
    return messages
