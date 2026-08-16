"""Optional MLflow adapter; persistence remains functional when MLflow is absent."""

from __future__ import annotations

from config import settings


def track_evaluation(metrics: dict, parameters: dict, tags: dict) -> dict:
    if not settings.MLFLOW_TRACKING_URI:
        return {"backend": "database-only", "run_id": None, "warning": None}
    try:
        import mlflow

        mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
        mlflow.set_experiment(settings.MLFLOW_EXPERIMENT)
        with mlflow.start_run(run_name=f"{parameters['engine']}:{parameters['dataset_version']}") as run:
            mlflow.log_params(parameters)
            mlflow.log_metrics({
                key: float(metrics[key]) for key in (
                    "risk_precision", "risk_recall", "risk_f1", "average_groundedness",
                )
            })
            mlflow.set_tags(tags)
            return {"backend": "mlflow", "run_id": run.info.run_id, "warning": None}
    except Exception as exc:
        return {"backend": "database-only", "run_id": None, "warning": f"MLflow unavailable: {type(exc).__name__}"}
