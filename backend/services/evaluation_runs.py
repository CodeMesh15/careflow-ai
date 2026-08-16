"""Run, persist, and retrieve versioned clinical AI evaluations."""

from __future__ import annotations

import json
from time import perf_counter
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from persistence.models import EvaluationRun
from security import Actor
from services.audit_log import append_audit_event
from services.clinical_evaluation import run_benchmark
from services.dataset_registry import load_dataset
from services.experiment_tracking import track_evaluation
from services.regression_policy import evaluate_regression


ENGINE = "offline-rules-v1"
MODEL_VERSION = "careflow-local-structurer-v1"
PROMPT_VERSION = "not-applicable"


def serialize_run(run: EvaluationRun, include_details: bool = False) -> dict:
    metrics = json.loads(run.metrics_json)
    if not include_details:
        metrics.pop("details", None)
    return {
        "id": run.id,
        "tenant_id": run.tenant_id,
        "dataset_version": run.dataset_version,
        "dataset_hash": run.dataset_hash,
        "engine": run.engine,
        "model_version": run.model_version,
        "prompt_version": run.prompt_version,
        "status": run.status,
        "case_count": run.case_count,
        "metrics": metrics,
        "regression": json.loads(run.regression_json),
        "duration_ms": run.duration_ms,
        "actor_id": run.actor_id,
        "tracking_backend": run.tracking_backend,
        "tracking_run_id": run.tracking_run_id,
        "created_at": run.created_at.isoformat(),
    }


def execute_evaluation_run(session: Session, dataset_version: str, actor: Actor) -> dict:
    cases, dataset = load_dataset(dataset_version)
    started = perf_counter()
    metrics = run_benchmark(cases)
    duration_ms = round((perf_counter() - started) * 1000)
    is_limitation_probe = dataset.get("purpose") == "limitation_probe"
    regression = {
        "applicable": False,
        "passed": None,
        "policy_version": "not-applicable",
        "checks": [],
    } if is_limitation_probe else {**evaluate_regression(metrics), "applicable": True}
    run_id = str(uuid4())
    tracking = track_evaluation(
        metrics,
        {
            "dataset_version": dataset_version,
            "dataset_hash": dataset["dataset_hash"],
            "engine": ENGINE,
            "model_version": MODEL_VERSION,
            "prompt_version": PROMPT_VERSION,
            "case_count": len(cases),
        },
        {
            "synthetic_data_only": "true",
            "evaluation_purpose": dataset.get("purpose", "regression"),
            "regression_passed": str(regression["passed"]).lower(),
        },
    )
    run = EvaluationRun(
        id=run_id,
        tenant_id=actor.tenant_id,
        dataset_version=dataset_version,
        dataset_hash=dataset["dataset_hash"],
        engine=ENGINE,
        model_version=MODEL_VERSION,
        prompt_version=PROMPT_VERSION,
        status="observed" if is_limitation_probe else ("passed" if regression["passed"] else "failed"),
        case_count=len(cases),
        risk_precision=metrics["risk_precision"],
        risk_recall=metrics["risk_recall"],
        risk_f1=metrics["risk_f1"],
        average_groundedness=metrics["average_groundedness"],
        passed_regression=bool(regression["passed"]),
        regression_json=json.dumps(regression, ensure_ascii=False, sort_keys=True),
        metrics_json=json.dumps(metrics, ensure_ascii=False, sort_keys=True),
        duration_ms=duration_ms,
        actor_id=actor.actor_id,
        tracking_backend=tracking["backend"],
        tracking_run_id=tracking["run_id"],
    )
    session.add(run)
    append_audit_event(
        session,
        aggregate_type="evaluation_run",
        aggregate_id=run_id,
        action="evaluation.completed",
        actor_id=actor.actor_id,
        actor_role=actor.role,
        tenant_id=actor.tenant_id,
        metadata={
            "dataset_version": dataset_version,
            "dataset_hash": dataset["dataset_hash"],
            "engine": ENGINE,
            "case_count": len(cases),
            "passed_regression": regression["passed"],
            "metrics": {key: metrics[key] for key in (
                "risk_precision", "risk_recall", "risk_f1", "average_groundedness",
            )},
            "tracking_backend": tracking["backend"],
        },
    )
    session.flush()
    result = serialize_run(run, include_details=False)
    result["tracking_warning"] = tracking["warning"]
    return result


def list_evaluation_runs(session: Session, tenant_id: str, limit: int = 25) -> list[dict]:
    runs = session.execute(
        select(EvaluationRun)
        .where(EvaluationRun.tenant_id == tenant_id)
        .order_by(EvaluationRun.created_at.desc()).limit(limit)
    ).scalars().all()
    return [serialize_run(run) for run in runs]


def get_evaluation_run(session: Session, run_id: str, tenant_id: str) -> dict | None:
    run = session.execute(
        select(EvaluationRun).where(EvaluationRun.id == run_id, EvaluationRun.tenant_id == tenant_id)
    ).scalar_one_or_none()
    return serialize_run(run, include_details=True) if run else None
