from fastapi import APIRouter, HTTPException
from app.models.schemas import PipelineRequest, PipelineResult
from app.services.pipeline import run_pipeline
from app.services.database import list_results, get_result, update_status
from app.services.generator import check_ollama_health

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


@router.get("/health")
async def health():
    """Check if Ollama is reachable and the model is loaded."""
    ok = await check_ollama_health()
    return {
        "ollama": "ready" if ok else "unavailable — run `ollama serve` and check model name",
        "status": "ok" if ok else "degraded",
    }


@router.post("/run", response_model=PipelineResult)
async def run(request: PipelineRequest):
    """
    Run the full pipeline for a single company URL.

    Example body:
    ```json
    {
      "company_url": "https://stripe.com",
      "profile": {
        "name": "Alex Kumar",
        "role": "Backend Engineer",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker"],
        "projects": [
          {
            "name": "PayFlow",
            "description": "Payment reconciliation service handling 10k txns/day",
            "tech_stack": ["Python", "FastAPI", "PostgreSQL", "Redis"]
          }
        ],
        "experience_years": 2,
        "extra_context": "Looking for backend roles at fintech companies"
      }
    }
    ```
    """
    try:
        result = await run_pipeline(request)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/results")
async def results(limit: int = 50):
    """List all outreach results (summary view)."""
    return await list_results(limit)


@router.get("/results/{result_id}")
async def result_detail(result_id: int):
    """Get full details for one outreach result."""
    data = await get_result(result_id)
    if not data:
        raise HTTPException(status_code=404, detail="Result not found")
    return data


@router.patch("/results/{result_id}/status")
async def set_status(result_id: int, status: str):
    """Update status: draft → sent → replied."""
    valid = {"draft", "sent", "replied", "ignored"}
    if status not in valid:
        raise HTTPException(400, detail=f"status must be one of {valid}")
    await update_status(result_id, status)
    return {"id": result_id, "status": status}
