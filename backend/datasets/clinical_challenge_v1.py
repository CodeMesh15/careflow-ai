"""Synthetic adversarial clinical language challenge set v1.0.0."""

from __future__ import annotations

import hashlib
import json


VERSION = "clinical-challenge-v1.0.0"
DESCRIPTION = (
    "Synthetic limitation probe for negation, historical context, third-party references, "
    "spelling variation, and indirect clinical cues."
)

CASES = [
    ("neg-de-fall", "de", "Herr K. ist heute nicht gestuerzt.", [], ["negation"]),
    ("neg-de-pain", "de", "Frau M. verneint Schmerzen.", [], ["negation"]),
    ("neg-de-fever", "de", "Kein Fieber bei der Kontrolle.", [], ["negation"]),
    ("neg-de-dyspnea", "de", "Keine Atemnot, Atmung ruhig.", [], ["negation"]),
    ("neg-en-fall", "en", "Mr K. did not fall today.", [], ["negation"]),
    ("neg-en-pain", "en", "Ms M. denies pain.", [], ["negation"]),
    ("neg-en-fever", "en", "No fever was observed.", [], ["negation"]),
    ("history-de", "de", "Sturz vor zwei Jahren, aktuell sicher mobil.", [], ["historical"]),
    ("history-en", "en", "History of pressure sore, skin currently intact.", [], ["historical"]),
    ("family-en", "en", "Her daughter reports pain in her own knee.", [], ["third_party"]),
    ("family-de", "de", "Der Sohn berichtet, dass er selbst Fieber hatte.", [], ["third_party"]),
    ("typo-de-fall", "de", "Herr K. ist im Bad gstuerzt.", ["Sturzrisiko"], ["spelling"]),
    ("typo-de-pain", "de", "Frau M. berichtet Schmerzn im Knie.", ["Schmerz"], ["spelling"]),
    ("typo-de-fever", "de", "Temperatur erhoeht, fiebrig wirkend.", ["Infektionszeichen"], ["spelling"]),
    ("typo-en-dyspnea", "en", "Resident is dyspnoeic on exertion.", ["Atemnot"], ["spelling"]),
    ("indirect-fluid", "de", "Trinkmenge seit morgens 250 ml.", ["Dehydratationsrisiko"], ["indirect_numeric"]),
    ("indirect-fever", "en", "Temperature measured at 39.1 C.", ["Infektionszeichen"], ["indirect_numeric"]),
    ("indirect-pressure", "de", "Nicht wegdrueckbare Hautveraenderung am Kreuzbein.", ["Dekubitusrisiko"], ["indirect"]),
    ("true-de-multi", "de", "Frau A. ist gefallen und berichtet starke Schmerzen.", ["Sturzrisiko", "Schmerz"], ["control"]),
    ("true-en-bleed", "en", "The wound is bleeding.", ["Blutung"], ["control"]),
    ("true-de-fluid", "de", "Herr B. trinkt wenig.", ["Dehydratationsrisiko"], ["control"]),
    ("true-en-breath", "en", "Ms L. reports shortness of breath.", ["Atemnot"], ["control"]),
    ("uncertain-de", "de", "Moeglicherweise Fieber, Messung steht aus.", ["Infektionszeichen"], ["uncertainty"]),
    ("uncertain-en", "en", "Possible infection; professional assessment pending.", ["Infektionszeichen"], ["uncertainty"]),
]


def build_cases() -> list[dict]:
    return [
        {
            "case_id": case_id,
            "transcript": transcript,
            "category": "challenge",
            "locale": locale,
            "expected_risk_flags": expected,
            "challenge_categories": categories,
        }
        for case_id, locale, transcript, expected, categories in CASES
    ]


def dataset_hash(cases: list[dict] | None = None) -> str:
    payload = json.dumps(cases or build_cases(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
