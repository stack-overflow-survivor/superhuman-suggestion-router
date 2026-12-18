from __future__ import annotations

try:
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel
except ImportError as error:  # pragma: no cover
    raise ImportError(
        "API extras are not installed. Run pip install -e '.[api]' first."
    ) from error

from .agent import SuggestionAgent

agent = SuggestionAgent()
app = FastAPI(title="Suggestion Router", version="0.1.0")


class RouteRequest(BaseModel):
    case_id: str
    policy: str = "full_router"


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "cases": len(agent.dataset.cases),
        "profiles": len(agent.dataset.profiles),
    }


@app.post("/route")
def route(request: RouteRequest) -> dict:
    try:
        return agent.decide_by_id(request.case_id, request.policy)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@app.get("/preference-pairs/stats")
def preference_pair_stats() -> dict:
    return agent.preference_pair_stats()
