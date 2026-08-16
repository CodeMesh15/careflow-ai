"""Grounding and benchmark utilities for clinical documentation drafts."""

from __future__ import annotations

import re
from dataclasses import dataclass

from services.voice_documentation import EMPTY_VALUES, RISK_TERMS, structure_locally


STOP_WORDS = {
    "aber", "also", "and", "auf", "aus", "bei", "das", "dem", "den", "der",
    "die", "ein", "eine", "for", "fuer", "für", "hat", "ist", "mit", "not",
    "oder", "the", "und", "von", "was", "wurde", "zum", "zur",
}


@dataclass(frozen=True)
class FieldEvidence:
    field: str
    value: str
    status: str
    support_score: float
    source_quote: str | None


@dataclass(frozen=True)
class GroundingResult:
    groundedness: float
    supported_fields: int
    unsupported_fields: int
    missing_fields: int
    evidence: list[FieldEvidence]
    review_required: bool


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.casefold()).strip(" .,:;!?-")


def _tokens(value: str) -> set[str]:
    return {
        token for token in re.findall(r"[\wäöüß]+", value.casefold())
        if len(token) >= 3 and token not in STOP_WORDS
    }


def _sentences(value: str) -> list[str]:
    protected = re.sub(r"\b([A-ZÄÖÜ])\.(?=\s+\w)", r"\1<initial-dot>", value.strip())
    return [
        part.replace("<initial-dot>", ".").strip()
        for part in re.split(r"(?<=[.!?])\s+|[;\n]+", protected)
        if part.strip()
    ]


def _is_missing(value: str) -> bool:
    normalized = _normalize(value)
    return not normalized or normalized in {_normalize(item) for item in EMPTY_VALUES.values()}


def _best_source(value: str, source_sentences: list[str]) -> tuple[float, str | None]:
    normalized_value = _normalize(value)
    if not normalized_value:
        return 0.0, None
    value_tokens = _tokens(value)
    best_score = 0.0
    best_sentence = None
    for sentence in source_sentences:
        normalized_sentence = _normalize(sentence)
        sentence_tokens = _tokens(sentence)
        if normalized_value in normalized_sentence or (
            len(sentence_tokens) >= 2 and normalized_sentence in normalized_value
        ):
            score = 1.0
        elif value_tokens:
            overlap = len(value_tokens & sentence_tokens) / len(value_tokens)
            score = min(0.95, overlap)
        else:
            score = 0.0
        if score > best_score:
            best_score = score
            best_sentence = sentence
    return round(best_score, 2), best_sentence


def evaluate_grounding(
    *,
    source_transcript: str,
    observation: str,
    actions: str,
    response: str,
    follow_up: str,
    risk_flags: list[str],
) -> GroundingResult:
    """Trace draft fields back to source text using conservative token overlap."""
    source_sentences = _sentences(source_transcript)
    evidence: list[FieldEvidence] = []
    for field, value in (
        ("observation", observation),
        ("actions", actions),
        ("response", response),
        ("follow_up", follow_up),
    ):
        if _is_missing(value):
            evidence.append(FieldEvidence(field, value, "missing", 0.0, None))
            continue
        score, quote = _best_source(value, source_sentences)
        status = "supported" if score >= 0.72 else "partial" if score >= 0.35 else "unsupported"
        evidence.append(FieldEvidence(field, value, status, score, quote))

    source_lower = source_transcript.casefold()
    for index, flag in enumerate(risk_flags):
        terms = RISK_TERMS.get(flag, (flag,))
        matched_term = next((term for term in terms if term.casefold() in source_lower), None)
        quote = next(
            (sentence for sentence in source_sentences if matched_term and matched_term.casefold() in sentence.casefold()),
            None,
        )
        score = 1.0 if matched_term else 0.0
        evidence.append(FieldEvidence(f"risk_flags[{index}]", flag, "supported" if matched_term else "unsupported", score, quote))

    assessed = [item for item in evidence if item.status != "missing"]
    groundedness = round(sum(item.support_score for item in assessed) / len(assessed), 2) if assessed else 0.0
    unsupported = sum(item.status == "unsupported" for item in evidence)
    return GroundingResult(
        groundedness=groundedness,
        supported_fields=sum(item.status == "supported" for item in evidence),
        unsupported_fields=unsupported,
        missing_fields=sum(item.status == "missing" for item in evidence),
        evidence=evidence,
        review_required=unsupported > 0 or any(item.status == "partial" for item in evidence),
    )


def run_benchmark(cases: list[dict]) -> dict:
    """Run the offline structurer against labeled risk cases."""
    true_positive = false_positive = false_negative = 0
    groundedness: list[float] = []
    details = []
    slices: dict[str, dict] = {}
    for case in cases:
        result = structure_locally(case["transcript"], case.get("category", "general"), case.get("locale", "de"))
        expected = {item.casefold() for item in case.get("expected_risk_flags", [])}
        predicted = {item.casefold() for item in result.risk_flags}
        true_positive += len(expected & predicted)
        false_positive += len(predicted - expected)
        false_negative += len(expected - predicted)
        grounding = evaluate_grounding(
            source_transcript=case["transcript"], observation=result.observation,
            actions=result.actions, response=result.response, follow_up=result.follow_up,
            risk_flags=result.risk_flags,
        )
        groundedness.append(grounding.groundedness)
        case_result = {
            "case_id": case.get("case_id", f"case-{len(details) + 1}"),
            "expected_risk_flags": sorted(expected),
            "predicted_risk_flags": result.risk_flags,
            "false_positive_flags": sorted(predicted - expected),
            "false_negative_flags": sorted(expected - predicted),
            "groundedness": grounding.groundedness,
            "challenge_categories": case.get("challenge_categories", []),
        }
        details.append(case_result)
        for category in case.get("challenge_categories", ["standard"]):
            row = slices.setdefault(category, {
                "case_count": 0, "cases_with_error": 0,
                "false_positive_flags": 0, "false_negative_flags": 0,
            })
            row["case_count"] += 1
            row["cases_with_error"] += int(bool(predicted ^ expected))
            row["false_positive_flags"] += len(predicted - expected)
            row["false_negative_flags"] += len(expected - predicted)

    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 1.0
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "case_count": len(cases),
        "risk_precision": round(precision, 3),
        "risk_recall": round(recall, 3),
        "risk_f1": round(f1, 3),
        "average_groundedness": round(sum(groundedness) / len(groundedness), 3) if groundedness else 0.0,
        "slices": slices,
        "details": details,
    }
