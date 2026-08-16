"""CI entry point: fail when versioned clinical evaluation metrics regress."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.clinical_evaluation import run_benchmark
from services.dataset_registry import load_dataset
from services.regression_policy import evaluate_regression


def main() -> int:
    cases, dataset = load_dataset("clinical-risk-v1.0.0")
    metrics = run_benchmark(cases)
    regression = evaluate_regression(metrics)
    summary = {
        key: metrics[key]
        for key in (
            "case_count",
            "risk_precision",
            "risk_recall",
            "risk_f1",
            "average_groundedness",
        )
    }
    print(json.dumps({"dataset": dataset, "metrics": summary, "regression": regression}, ensure_ascii=False, indent=2))
    return 0 if regression["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
