"""Persisted evaluation dataset and run APIs."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from persistence.database import session_scope
from security import Actor, require_roles
from services.dataset_registry import list_datasets
from services.evaluation_runs import execute_evaluation_run, get_evaluation_run, list_evaluation_runs

router = APIRouter(prefix="/api/evaluations", tags=["persisted evaluations"])


class RunRequest(BaseModel):
    dataset_version: str = "clinical-risk-v1.0.0"


@router.get("/datasets")
async def datasets(actor: Annotated[Actor, Depends(require_roles("evaluator", "reviewer", "admin"))]):
    return {"datasets": list_datasets(), "actor_role": actor.role, "tenant_id": actor.tenant_id}


@router.post("/runs")
async def create_run(
    request: RunRequest,
    actor: Annotated[Actor, Depends(require_roles("evaluator", "admin"))],
):
    try:
        with session_scope() as session:
            return execute_evaluation_run(session, request.dataset_version, actor)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Dataset version not found.") from exc


@router.get("/runs")
async def runs(
    actor: Annotated[Actor, Depends(require_roles("evaluator", "reviewer", "admin"))],
    limit: int = Query(default=25, ge=1, le=100),
):
    with session_scope() as session:
        return {"runs": list_evaluation_runs(session, actor.tenant_id, limit), "actor_role": actor.role, "tenant_id": actor.tenant_id}


@router.get("/runs/{run_id}")
async def run_detail(
    run_id: str,
    actor: Annotated[Actor, Depends(require_roles("evaluator", "reviewer", "admin"))],
):
    with session_scope() as session:
        result = get_evaluation_run(session, run_id, actor.tenant_id)
    if not result:
        raise HTTPException(status_code=404, detail="Evaluation run not found.")
    return {**result, "actor_role": actor.role, "tenant_id": actor.tenant_id}
