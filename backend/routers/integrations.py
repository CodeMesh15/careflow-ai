"""Operational integration hub APIs."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from persistence.database import session_scope
from security import Actor, require_roles
from services.integration_hub import (
    IntegrationConflict, IntegrationNotFound, dispatch_delivery, enqueue_delivery,
    list_connectors, list_deliveries, list_mappings, retry_delivery, upsert_mapping,
)


router = APIRouter(prefix="/api/integrations", tags=["integration hub"])


class MappingRequest(BaseModel):
    resource_type: str = Field(min_length=1, max_length=80)
    mappings: dict[str, str] = Field(min_length=1, max_length=100)


class DeliveryRequest(BaseModel):
    connector_key: str = Field(min_length=1, max_length=80)
    idempotency_key: str = Field(min_length=8, max_length=120)
    bundle: dict[str, Any]


@router.get("/connectors")
async def connectors(actor: Annotated[Actor, Depends(require_roles("reviewer", "evaluator", "admin"))]):
    with session_scope() as session:
        return {"connectors": list_connectors(session, actor.tenant_id), "tenant_id": actor.tenant_id}


@router.get("/mappings")
async def mappings(actor: Annotated[Actor, Depends(require_roles("reviewer", "evaluator", "admin"))]):
    with session_scope() as session:
        return {"mappings": list_mappings(session, actor.tenant_id), "tenant_id": actor.tenant_id}


@router.put("/mappings/{connector_key}")
async def save_mapping(
    connector_key: str, request: MappingRequest,
    actor: Annotated[Actor, Depends(require_roles("admin"))],
):
    try:
        with session_scope() as session:
            return upsert_mapping(session, connector_key, request.resource_type, request.mappings, actor)
    except IntegrationNotFound as exc:
        raise HTTPException(status_code=404, detail="Connector not found.") from exc


@router.get("/deliveries")
async def deliveries(
    actor: Annotated[Actor, Depends(require_roles("reviewer", "evaluator", "admin"))],
    limit: int = Query(default=50, ge=1, le=100),
):
    with session_scope() as session:
        return {"deliveries": list_deliveries(session, actor.tenant_id, limit), "tenant_id": actor.tenant_id}


@router.post("/deliveries")
async def enqueue(
    request: DeliveryRequest, response: Response,
    actor: Annotated[Actor, Depends(require_roles("nurse", "admin"))],
):
    try:
        with session_scope() as session:
            result, created = enqueue_delivery(
                session, request.connector_key, request.idempotency_key, request.bundle, actor
            )
            response.status_code = 201 if created else 200
            return {**result, "idempotent_replay": not created}
    except IntegrationNotFound as exc:
        raise HTTPException(status_code=404, detail="Connector not found.") from exc
    except IntegrationConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/deliveries/{delivery_id}/dispatch")
async def dispatch(
    delivery_id: str,
    actor: Annotated[Actor, Depends(require_roles("admin"))],
):
    try:
        with session_scope() as session:
            return dispatch_delivery(session, delivery_id, actor)
    except IntegrationNotFound as exc:
        raise HTTPException(status_code=404, detail="Delivery not found.") from exc
    except IntegrationConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/deliveries/{delivery_id}/retry")
async def retry(
    delivery_id: str,
    actor: Annotated[Actor, Depends(require_roles("admin"))],
):
    try:
        with session_scope() as session:
            return retry_delivery(session, delivery_id, actor)
    except IntegrationNotFound as exc:
        raise HTTPException(status_code=404, detail="Delivery not found.") from exc
    except IntegrationConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
