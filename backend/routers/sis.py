"""SIS care-planning endpoints."""

from typing import Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from services.care_planning import evaluate_sis_draft, generate_sis_draft
from security import require_roles

router = APIRouter(
    prefix="/api/sis",
    tags=["SIS care planning"],
    dependencies=[Depends(require_roles("nurse", "reviewer", "admin"))],
)


class GenerateRequest(BaseModel):
    transcript: str = Field(min_length=3, max_length=20_000)
    resident_reference: str | None = Field(default=None, max_length=100)
    locale: Literal["de", "en"] = "de"


class EvaluateRequest(BaseModel):
    care_plan: dict[str, Any]


@router.post("/generate")
async def generate(request: GenerateRequest):
    return generate_sis_draft(request.transcript, request.locale, request.resident_reference)


@router.post("/evaluate")
async def evaluate(request: EvaluateRequest):
    return evaluate_sis_draft(request.care_plan)
