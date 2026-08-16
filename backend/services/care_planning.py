"""Conservative SIS draft generation from resident conversation text."""

from __future__ import annotations

import re

from services.voice_documentation import EMPTY_VALUES, structure_locally


SIS_DOMAINS = {
    "cognition_communication": {
        "de": "Kognitive und kommunikative Fähigkeiten", "en": "Cognition and communication",
        "terms": ("orientiert", "verwirrt", "kommun", "spricht", "erkennt", "gedaechtnis", "gedächtnis", "memory", "confused", "communicat"),
    },
    "mobility": {
        "de": "Mobilität und Beweglichkeit", "en": "Mobility",
        "terms": ("mobil", "laufen", "gehen", "transfer", "rollstuhl", "rollator", "stehen", "walk", "wheelchair"),
    },
    "health_demands": {
        "de": "Krankheitsbezogene Anforderungen", "en": "Health-related demands",
        "terms": ("schmerz", "medik", "wunde", "atem", "blutdruck", "diabetes", "pain", "medication", "wound"),
    },
    "self_care": {
        "de": "Selbstversorgung", "en": "Self-care",
        "terms": ("essen", "trinken", "koerperpflege", "körperpflege", "duschen", "toilette", "anziehen", "eat", "drink", "bathing", "toilet"),
    },
    "social_relationships": {
        "de": "Leben in sozialen Beziehungen", "en": "Social relationships",
        "terms": ("famil", "besuch", "einsam", "gruppe", "freund", "social", "visitor", "relative"),
    },
    "living_environment": {
        "de": "Wohnen und Häuslichkeit", "en": "Living environment",
        "terms": ("zimmer", "wohnung", "treppe", "haushalt", "room", "home", "stairs", "household"),
    },
}


def _sentences(transcript: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|[;\n]+", transcript.strip()) if part.strip()]


def generate_sis_draft(transcript: str, locale: str = "de", resident_reference: str | None = None) -> dict:
    locale = locale if locale in {"de", "en"} else "de"
    sentences = _sentences(transcript)
    domains = []
    for key, config in SIS_DOMAINS.items():
        evidence = [sentence for sentence in sentences if any(term in sentence.casefold() for term in config["terms"])]
        domains.append({
            "key": key,
            "label": config[locale],
            "content": "\n".join(evidence) if evidence else EMPTY_VALUES[locale],
            "source_quotes": evidence,
            "needs_assessment": not evidence,
        })

    structured = structure_locally(transcript, "general", locale)
    measures = []
    for value, source in ((structured.actions, "explicit_action"), (structured.follow_up, "explicit_follow_up")):
        if value not in EMPTY_VALUES.values():
            measures.extend({"text": line, "source": source} for line in value.splitlines() if line.strip())

    missing = [domain["label"] for domain in domains if domain["needs_assessment"]]
    return {
        "resident_reference": resident_reference,
        "locale": locale,
        "domains": domains,
        "risk_flags": structured.risk_flags,
        "draft_measures": measures,
        "open_questions": [
            (f"Information zu '{label}' ergänzen." if locale == "de" else f"Add information for '{label}'.")
            for label in missing
        ],
        "source_transcript": transcript,
        "status": "draft",
        "human_review_required": True,
    }


def evaluate_sis_draft(plan: dict) -> dict:
    domains = plan.get("domains", [])
    covered = sum(not item.get("needs_assessment", True) for item in domains)
    domain_score = round((covered / len(SIS_DOMAINS)) * 75) if domains else 0
    measures = plan.get("draft_measures", [])
    measure_score = 15 if measures else 0
    risks = plan.get("risk_flags", [])
    risk_score = 10 if not risks or measures else 0
    score = domain_score + measure_score + risk_score
    return {
        "score": score,
        "covered_domains": covered,
        "total_domains": len(SIS_DOMAINS),
        "open_question_count": len(plan.get("open_questions", [])),
        "risk_follow_up_present": not risks or bool(measures),
        "level": "ready" if score >= 85 else "review" if score >= 55 else "incomplete",
        "human_review_required": True,
    }
