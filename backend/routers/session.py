"""Authenticated session introspection."""

from typing import Annotated

from fastapi import APIRouter, Depends

from config import settings
from security import Actor, require_roles


router = APIRouter(prefix="/api/session", tags=["session"])


@router.get("")
async def current_session(
    actor: Annotated[Actor, Depends(require_roles("nurse", "reviewer", "evaluator", "admin"))],
):
    return {
        "actor_id": actor.actor_id,
        "role": actor.role,
        "tenant_id": actor.tenant_id,
        "auth_mode": settings.AUTH_MODE,
    }
