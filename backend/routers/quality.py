'''API endpoints for documentation quality and shift handover.'''

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from services.quality_assurance import audit_documentation, handover_priority
from security import require_roles

router = APIRouter(
    prefix='/api/quality',
    tags=['quality assurance'],
    dependencies=[Depends(require_roles('nurse', 'reviewer', 'admin'))],
)


class AuditRequest(BaseModel):
    resident_reference: str | None = Field(default=None, max_length=100)
    documented_at: datetime | None = None
    observation: str = Field(default='', max_length=6000)
    actions: str = Field(default='', max_length=6000)
    response: str = Field(default='', max_length=6000)
    follow_up: str = Field(default='', max_length=6000)
    risk_flags: list[str] = Field(default_factory=list, max_length=30)
    locale: Literal['de', 'en'] = 'de'


class CheckResponse(BaseModel):
    key: str
    label: str
    status: Literal['pass', 'warn', 'fail']
    points: int
    max_points: int
    message: str


class AuditResponse(BaseModel):
    score: int = Field(ge=0, le=100)
    level: Literal['ready', 'review', 'critical']
    checks: list[CheckResponse]
    recommendations: list[str]
    checked_at: datetime
    human_review_required: Literal[True] = True


class HandoverEntry(BaseModel):
    resident_reference: str = Field(min_length=1, max_length=100)
    documented_at: datetime | None = None
    observation: str = Field(min_length=3, max_length=6000)
    actions: str = Field(default='', max_length=6000)
    response: str = Field(default='', max_length=6000)
    follow_up: str = Field(default='', max_length=6000)
    risk_flags: list[str] = Field(default_factory=list, max_length=30)


class HandoverRequest(BaseModel):
    entries: list[HandoverEntry] = Field(min_length=1, max_length=100)
    locale: Literal['de', 'en'] = 'de'


class HandoverItem(BaseModel):
    resident_reference: str
    documented_at: datetime | None
    priority: Literal['urgent', 'watch', 'routine']
    observation: str
    actions: str
    response: str
    follow_up: str
    risk_flags: list[str]


class HandoverResponse(BaseModel):
    generated_at: datetime
    urgent: list[HandoverItem]
    watch: list[HandoverItem]
    routine: list[HandoverItem]
    unresolved_count: int
    human_review_required: Literal[True] = True


@router.post('/audit', response_model=AuditResponse)
async def audit(request: AuditRequest):
    result = audit_documentation(**request.model_dump())
    return AuditResponse(
        score=result.score,
        level=result.level,
        checks=[CheckResponse(**check.__dict__) for check in result.checks],
        recommendations=result.recommendations,
        checked_at=datetime.now(timezone.utc),
    )


@router.post('/handover', response_model=HandoverResponse)
async def handover(request: HandoverRequest):
    grouped: dict[str, list[HandoverItem]] = {'urgent': [], 'watch': [], 'routine': []}
    unresolved = 0
    for entry in request.entries:
        priority = handover_priority(entry.observation, entry.follow_up, entry.risk_flags)
        item = HandoverItem(priority=priority, **entry.model_dump())
        grouped[priority].append(item)
        if entry.follow_up.strip() and entry.follow_up.strip().casefold() not in {'-', 'nicht erwaehnt', 'not mentioned'}:
            unresolved += 1

    def sort_time(item: HandoverItem) -> datetime:
        value = item.documented_at or datetime.min.replace(tzinfo=timezone.utc)
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)

    for items in grouped.values():
        items.sort(key=sort_time, reverse=True)
    return HandoverResponse(
        generated_at=datetime.now(timezone.utc),
        urgent=grouped['urgent'],
        watch=grouped['watch'],
        routine=grouped['routine'],
        unresolved_count=unresolved,
    )
