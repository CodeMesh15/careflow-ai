"""Clinical risk extraction dataset v1.0.0 (synthetic, 200 cases)."""

from __future__ import annotations

import hashlib
import json


VERSION = "clinical-risk-v1.0.0"
DESCRIPTION = "Synthetic German/English nursing notes for risk extraction and source grounding."

BASE_CASES = [
    ("de-fall", "de", "incident", "Herr K. ist im Bad gestürzt.", ["Sturzrisiko"]),
    ("de-pain", "de", "general", "Frau M. berichtet Schmerzen im rechten Knie.", ["Schmerz"]),
    ("de-infection", "de", "vitals", "Bei Herrn T. wurde Fieber beobachtet.", ["Infektionszeichen"]),
    ("de-dyspnea", "de", "general", "Frau L. ist kurzatmig und berichtet Atemnot.", ["Atemnot"]),
    ("de-bleeding", "de", "wound", "Die Wunde am linken Arm blutet.", ["Blutung"]),
    ("de-hydration", "de", "nutrition", "Herr B. trinkt wenig.", ["Dehydratationsrisiko"]),
    ("de-pressure", "de", "wound", "Am Rücken wurde eine Druckstelle beobachtet.", ["Dekubitusrisiko"]),
    ("de-multi", "de", "incident", "Frau A. ist gefallen und berichtet starke Schmerzen.", ["Sturzrisiko", "Schmerz"]),
    ("de-routine-food", "de", "nutrition", "Frau S. hat das Frühstück vollständig gegessen.", []),
    ("de-routine-social", "de", "general", "Herr N. nahm an der Gruppenaktivität teil.", []),
    ("en-fall", "en", "incident", "Mr K. fell in the bathroom.", ["Sturzrisiko"]),
    ("en-pain", "en", "general", "Ms M. reports pain in her right knee.", ["Schmerz"]),
    ("en-infection", "en", "vitals", "Mr T. has a fever.", ["Infektionszeichen"]),
    ("en-dyspnea", "en", "general", "Ms L. reports shortness of breath.", ["Atemnot"]),
    ("en-bleeding", "en", "wound", "The wound on the left arm is bleeding.", ["Blutung"]),
    ("en-hydration", "en", "nutrition", "Mr B. has low fluid intake.", ["Dehydratationsrisiko"]),
    ("en-pressure", "en", "wound", "A pressure sore was observed on the back.", ["Dekubitusrisiko"]),
    ("en-multi", "en", "incident", "Ms A. fell and reports severe pain.", ["Sturzrisiko", "Schmerz"]),
    ("en-routine-food", "en", "nutrition", "Ms S. finished breakfast.", []),
    ("en-routine-social", "en", "general", "Mr N. joined the group activity.", []),
]

CONTEXTS = {
    "de": [
        "Im Frühdienst", "Bei der Kontrolle", "Nach dem Frühstück", "Vor der Übergabe",
        "Im Bewohnerzimmer", "Während der Versorgung", "Am Vormittag", "Am Nachmittag",
        "Bei der Dokumentation", "Im Spätdienst",
    ],
    "en": [
        "During the early shift", "At the review", "After breakfast", "Before handover",
        "In the resident room", "During care", "In the morning", "In the afternoon",
        "At documentation time", "During the late shift",
    ],
}


def build_cases() -> list[dict]:
    cases = []
    for base_id, locale, category, statement, expected in BASE_CASES:
        for index, context in enumerate(CONTEXTS[locale], start=1):
            cases.append({
                "case_id": f"{base_id}-{index:02d}",
                "transcript": f"{context}: {statement}",
                "category": category,
                "locale": locale,
                "expected_risk_flags": expected,
            })
    return cases


def dataset_hash(cases: list[dict] | None = None) -> str:
    payload = json.dumps(cases or build_cases(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
