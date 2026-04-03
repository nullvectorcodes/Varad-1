from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.services.database import init_db
from app.routers.pipeline import router as pipeline_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="Cold Outreach System",
    description="Scrape → match → generate personalized emails via Ollama",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(pipeline_router)


@app.get("/", tags=["root"])
async def root():
    return {
        "message": "Cold Outreach API",
        "docs": "/docs",
        "health": "/pipeline/health",
    }
