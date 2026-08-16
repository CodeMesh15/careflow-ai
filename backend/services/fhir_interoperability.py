"""FHIR R4 document export with local structural validation."""

from __future__ import annotations

import hashlib
import html
import re
from datetime import datetime, timezone
from uuid import uuid4


def _id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:20]}"


def _iso(value: datetime | None) -> str:
    value = value or datetime.now(timezone.utc)
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat().replace("+00:00", "Z")


def _narrative(label: str, value: str) -> dict:
    safe = html.escape(value or "Not mentioned").replace("\n", "<br/>")
    return {
        "status": "generated",
        "div": f'<div xmlns="http://www.w3.org/1999/xhtml"><b>{html.escape(label)}</b><p>{safe}</p></div>',
    }


def build_fhir_document(document: dict) -> dict:
    """Create a review-state FHIR document without asserting a diagnosis."""
    resident = document.get("resident_reference") or "anonymous-resident"
    resident_hash = hashlib.sha256(resident.encode("utf-8")).hexdigest()[:20]
    source_hash = hashlib.sha256(document.get("source_transcript", "").encode("utf-8")).hexdigest()
    patient_id = f"resident-{resident_hash}"
    composition_id = _id("composition")
    device_id = _id("device")
    recorded_at = _iso(document.get("documented_at"))

    patient = {
        "resourceType": "Patient",
        "id": patient_id,
        "identifier": [{"system": "https://careflow.local/resident-reference-hash", "value": resident_hash}],
    }
    device = {
        "resourceType": "Device",
        "id": device_id,
        "status": "active",
        "deviceName": [{"name": "CareFlow AI documentation assistant", "type": "user-friendly-name"}],
    }
    flags = []
    for risk in document.get("risk_flags", []):
        flags.append({
            "resourceType": "Flag",
            "id": _id("flag"),
            "status": "active",
            "category": [{"text": "Documentation review signal"}],
            "code": {"text": str(risk)},
            "subject": {"reference": f"Patient/{patient_id}"},
            "period": {"start": recorded_at},
        })

    sections = []
    for key, title in (
        ("observation", "Observation"), ("actions", "Actions"),
        ("response", "Response / outcome"), ("follow_up", "Follow-up"),
    ):
        sections.append({"title": title, "text": _narrative(title, document.get(key, ""))})
    if flags:
        sections.append({
            "title": "Documentation review signals",
            "text": _narrative("Signals", ", ".join(str(item) for item in document.get("risk_flags", []))),
            "entry": [{"reference": f"Flag/{item['id']}"} for item in flags],
        })

    composition = {
        "resourceType": "Composition",
        "id": composition_id,
        "meta": {"tag": [{"system": "https://careflow.local/review-state", "code": "human-review-required"}]},
        "status": "preliminary",
        "type": {"text": "Nursing care documentation draft"},
        "subject": {"reference": f"Patient/{patient_id}"},
        "date": recorded_at,
        "author": [{"reference": f"Device/{device_id}"}],
        "title": document.get("title") or "Nursing documentation draft",
        "confidentiality": "N",
        "section": sections,
    }
    provenance = {
        "resourceType": "Provenance",
        "id": _id("provenance"),
        "target": [{"reference": f"Composition/{composition_id}"}],
        "recorded": _iso(None),
        "agent": [{
            "type": {"text": "Assembler"},
            "who": {"reference": f"Device/{device_id}"},
        }],
        "entity": [{
            "role": "source",
            "what": {"identifier": {"system": "https://careflow.local/source-sha256", "value": source_hash}},
        }],
    }
    resources = [composition, patient, device, *flags, provenance]
    return {
        "resourceType": "Bundle",
        "id": _id("bundle"),
        "meta": {"tag": [{"system": "https://careflow.local/export-state", "code": "draft-not-for-production-write"}]},
        "identifier": {"system": "https://careflow.local/document-bundles", "value": str(uuid4())},
        "type": "document",
        "timestamp": _iso(None),
        "entry": [{"fullUrl": f"urn:uuid:{uuid4()}", "resource": resource} for resource in resources],
    }


def validate_fhir_document(bundle: dict) -> dict:
    """Validate the structural subset this prototype emits; not certification."""
    issues: list[dict] = []

    def issue(path: str, message: str, severity: str = "error") -> None:
        issues.append({"severity": severity, "path": path, "message": message})

    if bundle.get("resourceType") != "Bundle":
        issue("resourceType", "Expected a FHIR Bundle.")
    if bundle.get("type") != "document":
        issue("type", "Document export requires Bundle.type=document.")
    entries = bundle.get("entry")
    if not isinstance(entries, list) or not entries:
        issue("entry", "A document Bundle requires entries.")
        entries = []

    resources = [entry.get("resource", {}) for entry in entries if isinstance(entry, dict)]
    references = {
        f"{resource.get('resourceType')}/{resource.get('id')}"
        for resource in resources if resource.get("resourceType") and resource.get("id")
    }
    for index, resource in enumerate(resources):
        if not resource.get("resourceType"):
            issue(f"entry[{index}].resource.resourceType", "Resource type is required.")
        if not resource.get("id"):
            issue(f"entry[{index}].resource.id", "Logical id is required.")

    composition = resources[0] if resources else {}
    if composition.get("resourceType") != "Composition":
        issue("entry[0]", "The first resource in a document Bundle must be a Composition.")
    else:
        for key in ("status", "type", "date", "author", "title"):
            if not composition.get(key):
                issue(f"entry[0].resource.{key}", f"Composition.{key} is required.")
        linked = [composition.get("subject", {}).get("reference")]
        linked.extend(item.get("reference") for item in composition.get("author", []) if isinstance(item, dict))
        for section in composition.get("section", []):
            linked.extend(item.get("reference") for item in section.get("entry", []) if isinstance(item, dict))
        for reference in filter(None, linked):
            if reference not in references:
                issue("Composition.reference", f"Unresolved internal reference: {reference}")

    return {
        "valid": not any(item["severity"] == "error" for item in issues),
        "issue_count": len(issues),
        "issues": issues,
        "validator": "careflow-fhir-r4-structural-v1",
        "certified": False,
    }
