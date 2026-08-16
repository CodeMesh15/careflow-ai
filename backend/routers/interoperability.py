"""FHIR interoperability endpoints."""

from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from services.fhir_interoperability import build_fhir_document, validate_fhir_document
from security import require_roles

router = APIRouter(
    prefix="/api/fhir",
    tags=["FHIR interoperability"],
    dependencies=[Depends(require_roles("nurse", "reviewer", "admin"))],
)


class FhirExportRequest(BaseModel):
    resident_reference: str | None = Field(default=None, max_length=100)
    documented_at: datetime | None = None
    title: str = Field(default="Nursing documentation draft", max_length=200)
    observation: str = Field(default="", max_length=6_000)
    actions: str = Field(default="", max_length=6_000)
    response: str = Field(default="", max_length=6_000)
    follow_up: str = Field(default="", max_length=6_000)
    risk_flags: list[str] = Field(default_factory=list, max_length=30)
    source_transcript: str = Field(default="", max_length=12_000)


class ValidateRequest(BaseModel):
    bundle: dict[str, Any]


@router.post("/export")
async def export_document(request: FhirExportRequest):
    bundle = build_fhir_document(request.model_dump())
    return {
        "bundle": bundle,
        "validation": validate_fhir_document(bundle),
        "export_state": "draft",
        "human_review_required": True,
        "production_write_enabled": False,
    }


@router.post("/validate")
async def validate(request: ValidateRequest):
    return validate_fhir_document(request.bundle)
