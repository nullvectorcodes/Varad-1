import aiosqlite
import json
from datetime import datetime
from app.config import get_settings
from app.models.schemas import PipelineResult

settings = get_settings()
DB_PATH = settings.database_url


async def init_db():
    """Create tables on startup."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS outreach (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                company_url TEXT NOT NULL,
                company_name TEXT,
                match_score INTEGER,
                selection_probability TEXT,
                email_subject TEXT,
                email_body  TEXT,
                status      TEXT DEFAULT 'draft',
                full_result TEXT,           -- JSON blob of PipelineResult
                created_at  TEXT
            )
        """)
        await db.commit()


async def save_result(result: PipelineResult) -> int:
    """Persist a pipeline result and return its row id."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            INSERT INTO outreach
                (company_url, company_name, match_score, selection_probability,
                 email_subject, email_body, status, full_result, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result.company_url,
                result.company_intel.company_name,
                result.match.match_score,
                result.match.selection_probability,
                result.email.subject,
                result.email.body,
                result.status,
                result.model_dump_json(),
                result.created_at.isoformat(),
            ),
        )
        await db.commit()
        return cursor.lastrowid


async def list_results(limit: int = 50) -> list[dict]:
    """Return recent outreach rows as plain dicts."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """
            SELECT id, company_url, company_name, match_score,
                   selection_probability, email_subject, status, created_at
            FROM outreach
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]


async def get_result(row_id: int) -> dict | None:
    """Return the full JSON blob for one row."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT full_result FROM outreach WHERE id = ?", (row_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return json.loads(row["full_result"])
            return None


async def update_status(row_id: int, status: str):
    """Update draft → sent → replied."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE outreach SET status = ? WHERE id = ?", (status, row_id)
        )
        await db.commit()
