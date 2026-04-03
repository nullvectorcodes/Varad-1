from fastapi import FastAPI
from contextlib import asynccontextmanager
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.services.database import init_db
from app.services.scanner import run_scan
from app.models.schemas import ScanRequest
from app.routers.scan import router as scan_router
from app.config import get_settings

settings = get_settings()
scheduler = AsyncIOScheduler()


async def _scheduled_scan():
    print("[scheduler] Running scheduled opportunity scan...")
    try:
        summary = await run_scan(ScanRequest())
        print(
            f"[scheduler] Scan complete — "
            f"{summary.new_this_scan} new, "
            f"{summary.high_priority} high priority, "
            f"{summary.calendar_synced} synced to calendar"
        )
        for alert in summary.alerts[:5]:
            print(f"[alert] {alert}")
    except Exception as e:
        print(f"[scheduler] Scan failed: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()

    # Schedule recurring scans
    scheduler.add_job(
        _scheduled_scan,
        trigger="interval",
        hours=settings.scan_interval_hours,
        id="opportunity_scan",
        replace_existing=True,
    )
    scheduler.start()
    print(f"[scheduler] Scan scheduled every {settings.scan_interval_hours}h")

    yield

    scheduler.shutdown()


app = FastAPI(
    title="Opportunity Intelligence System",
    description="Automated hackathon, internship, and hiring opportunity tracker with Google Calendar sync",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(scan_router)


@app.get("/", tags=["root"])
async def root():
    return {
        "message": "Opportunity Intelligence API",
        "docs": "/docs",
        "endpoints": {
            "run_scan":    "POST /scan/run",
            "list":        "GET  /scan/opportunities",
            "timeline":    "GET  /scan/timeline",
            "alerts":      "GET  /scan/alerts",
            "health":      "GET  /scan/health",
        },
    }
