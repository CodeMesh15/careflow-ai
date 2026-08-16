"""Metric regression policy used by the API and CI command."""

from __future__ import annotations

import json
from pathlib import Path


BASELINE_PATH = Path(__file__).resolve().parents[1] / "evaluation_baseline.json"


def load_policy() -> dict:
    return json.loads(BASELINE_PATH.read_text(encoding="utf-8"))


def evaluate_regression(metrics: dict, policy: dict | None = None) -> dict:
    policy = policy or load_policy()
    checks = []
    for metric, minimum in policy["minimums"].items():
        actual = float(metrics.get(metric, 0))
        checks.append({
            "metric": metric,
            "minimum": minimum,
            "actual": actual,
            "passed": actual >= minimum,
        })
    return {
        "passed": all(check["passed"] for check in checks),
        "policy_version": policy["policy_version"],
        "checks": checks,
    }
