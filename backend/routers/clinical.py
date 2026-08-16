"""Clinical AI evaluation endpoints."""

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from services.clinical_evaluation import evaluate_grounding, run_benchmark
from security import require_roles

router = APIRouter(
    prefix="/api/clinical",
    tags=["clinical AI evaluation"],
    dependencies=[Depends(require_roles("evaluator", "reviewer", "admin"))],
)


class GroundingRequest(BaseModel):
    source_transcript: str = Field(min_length=3, max_length=12_000)
    observation: str = Field(default="", max_length=6_000)
    actions: str = Field(default="", max_length=6_000)
    response: str = Field(default="", max_length=6_000)
    follow_up: str = Field(default="", max_length=6_000)
    risk_flags: list[str] = Field(default_factory=list, max_length=30)


class EvidenceResponse(BaseModel):
    field: str
    value: str
    status: Literal["supported", "partial", "unsupported", "missing"]
    support_score: float = Field(ge=0, le=1)
    source_quote: str | None


class GroundingResponse(BaseModel):
    groundedness: float = Field(ge=0, le=1)
    supported_fields: int
    unsupported_fields: int
    missing_fields: int
    evidence: list[EvidenceResponse]
    review_required: bool
    method: Literal["source-token-overlap-v1"] = "source-token-overlap-v1"
    human_review_required: Literal[True] = True


class BenchmarkCase(BaseModel):
    case_id: str | None = Field(default=None, max_length=80)
    transcript: str = Field(min_length=3, max_length=12_000)
    category: Literal["general", "wound", "medication", "mobility", "nutrition", "vitals", "incident"] = "general"
    locale: Literal["de", "en"] = "de"
    expected_risk_flags: list[str] = Field(default_factory=list, max_length=30)


class BenchmarkRequest(BaseModel):
    cases: list[BenchmarkCase] = Field(min_length=1, max_length=500)


@router.post("/evaluate", response_model=GroundingResponse)
async def evaluate(request: GroundingRequest):
    result = evaluate_grounding(**request.model_dump())
    return GroundingResponse(
        groundedness=result.groundedness,
        supported_fields=result.supported_fields,
        unsupported_fields=result.unsupported_fields,
        missing_fields=result.missing_fields,
        evidence=[EvidenceResponse(**item.__dict__) for item in result.evidence],
        review_required=result.review_required,
    )


@router.post("/benchmark")
async def benchmark(request: BenchmarkRequest):
    return {
        **run_benchmark([item.model_dump() for item in request.cases]),
        "method": "offline-rules-v1",
        "synthetic_data_only": True,
    }
