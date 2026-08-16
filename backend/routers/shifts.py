"""Shift scheduling endpoints."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from services.shift_scheduling import generate_schedule
from security import require_roles

router = APIRouter(
    prefix="/api/shift",
    tags=["shift scheduling"],
    dependencies=[Depends(require_roles("evaluator", "admin"))],
)


class StaffMember(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=120)
    qualifications: list[str] = Field(default_factory=list, max_length=30)
    available_shifts: list[str] = Field(default_factory=list, max_length=100)
    preferred_shifts: list[str] = Field(default_factory=list, max_length=100)
    max_assignments: int = Field(default=5, ge=1, le=31)


class ShiftRequirement(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    label: str = Field(min_length=1, max_length=120)
    required_staff: int = Field(default=1, ge=1, le=100)
    required_qualifications: list[str] = Field(default_factory=list, max_length=30)


class Constraints(BaseModel):
    shifts: list[ShiftRequirement] = Field(min_length=1, max_length=100)


class GenerateRequest(BaseModel):
    staff: list[StaffMember] = Field(min_length=1, max_length=500)
    constraints: Constraints


@router.post("/generate")
async def generate(request: GenerateRequest):
    return generate_schedule(
        [item.model_dump() for item in request.staff],
        [item.model_dump() for item in request.constraints.shifts],
    )
