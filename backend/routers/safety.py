"""Medication and vital-sign exception endpoints."""

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, model_validator

from services.safety_monitor import VITAL_RULES, analyze_medications, analyze_vitals, summarize_exceptions
from security import require_roles

router = APIRouter(
    prefix="/api/safety",
    tags=["medication and vital exceptions"],
    dependencies=[Depends(require_roles("nurse", "reviewer", "admin"))],
)


class VitalReading(BaseModel):
    resident_reference: str = Field(min_length=1, max_length=100)
    observed_at: datetime
    vital_type: Literal["systolic_bp", "diastolic_bp", "pulse", "spo2", "temperature", "glucose"]
    value: float
    unit: str = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def expected_unit(self):
        expected = VITAL_RULES[self.vital_type]["unit"]
        if self.unit != expected:
            raise ValueError(f"{self.vital_type} expects unit {expected}")
        return self


class MedicationEvent(BaseModel):
    resident_reference: str = Field(min_length=1, max_length=100)
    medication_name: str = Field(min_length=1, max_length=200)
    scheduled_at: datetime
    administered_at: datetime | None = None
    status: Literal["given", "omitted", "refused", "delayed", "not_available"]
    note: str = Field(default="", max_length=2_000)


class SafetyAnalyzeRequest(BaseModel):
    vitals: list[VitalReading] = Field(default_factory=list, max_length=2_000)
    medications: list[MedicationEvent] = Field(default_factory=list, max_length=2_000)
    late_grace_minutes: int = Field(default=60, ge=0, le=720)


@router.post("/analyze")
async def analyze(request: SafetyAnalyzeRequest):
    vital_exceptions = analyze_vitals([item.model_dump() for item in request.vitals])
    medication_exceptions = analyze_medications(
        [item.model_dump() for item in request.medications], request.late_grace_minutes,
    )
    exceptions = sorted(
        [*vital_exceptions, *medication_exceptions],
        key=lambda item: (item["severity"] != "critical", item["observed_at"]),
    )
    return {
        "summary": summarize_exceptions(exceptions),
        "exceptions": exceptions,
        "threshold_profile": "facility-demo-threshold-v1",
        "decision_support_only": True,
        "human_review_required": True,
    }


@router.get("/thresholds")
async def thresholds():
    return {
        "profile": "facility-demo-threshold-v1",
        "rules": VITAL_RULES,
        "configurable_by_facility": True,
        "medical_device": False,
    }
