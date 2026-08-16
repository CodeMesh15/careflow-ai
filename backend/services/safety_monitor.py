"""Explainable medication and vital-sign exception detection."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from math import sqrt


VITAL_RULES = {
    "systolic_bp": {"unit": "mmHg", "warning_low": 90, "critical_low": 80, "warning_high": 180, "critical_high": 200},
    "diastolic_bp": {"unit": "mmHg", "warning_low": 50, "critical_low": 40, "warning_high": 120, "critical_high": 130},
    "pulse": {"unit": "bpm", "warning_low": 50, "critical_low": 40, "warning_high": 120, "critical_high": 140},
    "spo2": {"unit": "%", "warning_low": 92, "critical_low": 88},
    "temperature": {"unit": "C", "warning_low": 35.5, "critical_low": 35.0, "warning_high": 38.0, "critical_high": 39.0},
    "glucose": {"unit": "mg/dL", "warning_low": 70, "critical_low": 54, "warning_high": 250, "critical_high": 300},
}


def _severity(value: float, rule: dict) -> tuple[str | None, str | None]:
    if "critical_low" in rule and value < rule["critical_low"]:
        return "critical", f"below critical review threshold ({rule['critical_low']} {rule['unit']})"
    if "critical_high" in rule and value > rule["critical_high"]:
        return "critical", f"above critical review threshold ({rule['critical_high']} {rule['unit']})"
    if "warning_low" in rule and value < rule["warning_low"]:
        return "warning", f"below review threshold ({rule['warning_low']} {rule['unit']})"
    if "warning_high" in rule and value > rule["warning_high"]:
        return "warning", f"above review threshold ({rule['warning_high']} {rule['unit']})"
    return None, None


def _z_score(value: float, history: list[float]) -> float | None:
    if len(history) < 3:
        return None
    mean = sum(history) / len(history)
    variance = sum((item - mean) ** 2 for item in history) / len(history)
    if variance == 0:
        return None
    return (value - mean) / sqrt(variance)


def analyze_vitals(readings: list[dict], custom_rules: dict | None = None) -> list[dict]:
    rules = {key: {**value, **(custom_rules or {}).get(key, {})} for key, value in VITAL_RULES.items()}
    history: dict[tuple[str, str], list[float]] = defaultdict(list)
    exceptions = []
    ordered = sorted(readings, key=lambda item: item["observed_at"])
    for reading in ordered:
        vital_type = reading["vital_type"]
        rule = rules[vital_type]
        key = (reading["resident_reference"], vital_type)
        value = float(reading["value"])
        severity, reason = _severity(value, rule)
        score = _z_score(value, history[key][-20:])
        if severity:
            exceptions.append({
                "kind": "vital_threshold", "severity": severity,
                "resident_reference": reading["resident_reference"],
                "observed_at": reading["observed_at"], "label": vital_type,
                "value": value, "unit": reading["unit"], "reason": reason,
                "source": "facility-demo-threshold-v1",
            })
        elif score is not None and abs(score) >= 2.5:
            exceptions.append({
                "kind": "vital_trend", "severity": "warning",
                "resident_reference": reading["resident_reference"],
                "observed_at": reading["observed_at"], "label": vital_type,
                "value": value, "unit": reading["unit"],
                "reason": f"deviates from this resident's recent values (z={score:.1f})",
                "source": "resident-history-zscore-v1",
            })
        history[key].append(value)
    return exceptions


def analyze_medications(events: list[dict], late_grace_minutes: int = 60) -> list[dict]:
    exceptions = []
    given_by_resident_medication: dict[tuple[str, str], list[datetime]] = defaultdict(list)
    for event in sorted(events, key=lambda item: item["scheduled_at"]):
        key = (event["resident_reference"], event["medication_name"].casefold().strip())
        status = event["status"]
        administered_at = event.get("administered_at")
        if status in {"omitted", "refused", "not_available"}:
            exceptions.append({
                "kind": "medication_status", "severity": "warning",
                "resident_reference": event["resident_reference"],
                "observed_at": event["scheduled_at"], "label": event["medication_name"],
                "value": status, "unit": None,
                "reason": f"administration status requires documented follow-up: {status}",
                "source": "administration-status-v1",
            })
        if status == "given" and not administered_at:
            exceptions.append({
                "kind": "medication_traceability", "severity": "warning",
                "resident_reference": event["resident_reference"],
                "observed_at": event["scheduled_at"], "label": event["medication_name"],
                "value": status, "unit": None, "reason": "given status has no administration timestamp",
                "source": "administration-traceability-v1",
            })
        if administered_at:
            delay = (administered_at - event["scheduled_at"]).total_seconds() / 60
            if delay > late_grace_minutes:
                exceptions.append({
                    "kind": "medication_delay", "severity": "warning",
                    "resident_reference": event["resident_reference"],
                    "observed_at": administered_at, "label": event["medication_name"],
                    "value": round(delay), "unit": "minutes",
                    "reason": f"recorded {round(delay)} minutes after scheduled time",
                    "source": "schedule-delay-v1",
                })
            if status == "given":
                previous = given_by_resident_medication[key]
                if any(abs((administered_at - item).total_seconds()) < 2 * 3600 for item in previous):
                    exceptions.append({
                        "kind": "possible_duplicate", "severity": "critical",
                        "resident_reference": event["resident_reference"],
                        "observed_at": administered_at, "label": event["medication_name"],
                        "value": status, "unit": None,
                        "reason": "another given event for the same medication exists within two hours",
                        "source": "duplicate-event-v1",
                    })
                previous.append(administered_at)
    return exceptions


def summarize_exceptions(exceptions: list[dict]) -> dict:
    return {
        "total": len(exceptions),
        "critical": sum(item["severity"] == "critical" for item in exceptions),
        "warning": sum(item["severity"] == "warning" for item in exceptions),
        "clear": len(exceptions) == 0,
    }
