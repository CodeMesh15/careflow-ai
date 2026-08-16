"""Development-only synthetic pilot scenario."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from config import settings
from persistence.database import session_scope
from security import Actor, require_roles
from services.demo_scenario import reset_scenario, scenario_status


router = APIRouter(prefix="/api/demo", tags=["synthetic pilot"])


def _require_demo_mode() -> None:
    if not settings.DEMO_MODE or settings.ENVIRONMENT != "development":
        raise HTTPException(status_code=404, detail="Not found.")


@router.get("")
async def status(actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))]):
    _require_demo_mode()
    with session_scope() as session:
        return scenario_status(session, actor)


@router.post("/reset")
async def reset(actor: Annotated[Actor, Depends(require_roles("admin"))]):
    _require_demo_mode()
    with session_scope() as session:
        return reset_scenario(session, actor)
