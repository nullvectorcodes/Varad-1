import aiosqlite
import json
import hashlib
from datetime import datetime
from app.config import get_settings
from app.models.schemas import Opportunity, Status

settings = get_settings()
DB_PATH = settings.database_url


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS opportunities (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                fingerprint         TEXT UNIQUE,
                title               TEXT,
                source              TEXT,
                url                 TEXT,
                type                TEXT,
                company             TEXT,
                deadline            TEXT,
                days_until_deadline INTEGER,
                priority_score      INTEGER,
                priority            TEXT,
                skill_match_score   INTEGER,
                selection_value     TEXT,
                hiring_potential    INTEGER,
                status              TEXT DEFAULT 'new',
                calendar_event_id   TEXT,
                full_json           TEXT,
                first_seen          TEXT
            )
        """)
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_priority ON opportunities(priority_score DESC)"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_deadline ON opportunities(deadline)"
        )
        await db.commit()


def make_fingerprint(title: str, source: str, url: str) -> str:
    raw = f"{title.lower().strip()}|{source}|{url}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


async def upsert_opportunity(opp: Opportunity) -> tuple[Opportunity, bool]:
    """Insert if new (by fingerprint), skip if exists. Returns (opp, is_new)."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id, status, calendar_event_id FROM opportunities WHERE fingerprint = ?",
            (opp.fingerprint,)
        ) as cursor:
            existing = await cursor.fetchone()

        if existing:
            opp.id = existing["id"]
            opp.status = Status(existing["status"])
            opp.calendar_event_id = existing["calendar_event_id"]
            return opp, False

        cursor = await db.execute(
            """INSERT INTO opportunities
               (fingerprint, title, source, url, type, company, deadline,
                days_until_deadline, priority_score, priority, skill_match_score,
                selection_value, hiring_potential, status, full_json, first_seen)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                opp.fingerprint,
                opp.title,
                opp.source,
                opp.url,
                opp.type.value,
                opp.company,
                opp.deadline.isoformat() if opp.deadline else None,
                opp.days_until_deadline,
                opp.priority_score,
                opp.priority.value,
                opp.skill_match_score,
                opp.selection_value,
                int(opp.hiring_potential),
                opp.status.value,
                opp.model_dump_json(),
                opp.first_seen.isoformat(),
            )
        )
        await db.commit()
        opp.id = cursor.lastrowid
        return opp, True


async def update_calendar_event(opp_id: int, event_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE opportunities SET calendar_event_id=?, status='calendar' WHERE id=?",
            (event_id, opp_id)
        )
        await db.commit()


async def update_status(opp_id: int, status: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE opportunities SET status=? WHERE id=?", (status, opp_id)
        )
        await db.commit()


async def list_opportunities(
    status: str | None = None,
    opp_type: str | None = None,
    min_priority: int = 0,
    limit: int = 100,
) -> list[dict]:
    clauses = ["priority_score >= ?"]
    params: list = [min_priority]
    if status:
        clauses.append("status = ?")
        params.append(status)
    if opp_type:
        clauses.append("type = ?")
        params.append(opp_type)
    where = " AND ".join(clauses)

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            f"""SELECT id, title, source, url, type, company, deadline,
                       days_until_deadline, priority_score, priority,
                       skill_match_score, selection_value, status,
                       calendar_event_id, first_seen
                FROM opportunities
                WHERE {where}
                ORDER BY priority_score DESC, deadline ASC
                LIMIT ?""",
            (*params, limit),
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]


async def get_opportunity(opp_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT full_json FROM opportunities WHERE id=?", (opp_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return json.loads(row["full_json"]) if row else None


async def get_deadline_alerts(within_days: int = 3) -> list[dict]:
    """Return high-priority opps with deadlines within N days."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT title, url, deadline, days_until_deadline, priority, type, company
               FROM opportunities
               WHERE days_until_deadline <= ? AND days_until_deadline >= 0
                 AND status NOT IN ('ignored', 'applied')
                 AND priority IN ('High', 'Medium')
               ORDER BY days_until_deadline ASC""",
            (within_days,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]
