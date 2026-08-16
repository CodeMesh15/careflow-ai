"""Voice documentation structuring with an optional OpenAI enhancement."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any


EMPTY_VALUES = {
    "de": "Nicht erwaehnt",
    "en": "Not mentioned",
}

CATEGORY_LABELS = {
    "de": {
        "general": "Pflegebericht",
        "wound": "Wunddokumentation",
        "medication": "Medikamentengabe",
        "mobility": "Mobilitaet",
        "nutrition": "Ernaehrung und Fluessigkeit",
        "vitals": "Vitalwerte",
        "incident": "Ereignisbericht",
    },
    "en": {
        "general": "Nursing report",
        "wound": "Wound documentation",
        "medication": "Medication administration",
        "mobility": "Mobility",
        "nutrition": "Nutrition and fluids",
        "vitals": "Vital signs",
        "incident": "Incident report",
    },
}

ACTION_TERMS = (
    "verabreicht", "gegeben", "gereicht", "durchgefuehrt", "durchgeführt",
    "mobilisiert", "gelagert", "gewechselt", "versorgt", "gereinigt",
    "aufgelegt", "applied", "administered", "assisted", "cleaned", "changed", "provided",
)
RESPONSE_TERMS = (
    "vertragen", "reagiert", "beschwerdefrei", "stabil", "verbessert",
    "verschlechtert", "verweigert", "tolerated", "responded", "stable",
    "improved", "declined", "refused",
)
FOLLOW_UP_TERMS = (
    "kontrolle", "beobachten", "weiter beobachten", "informieren", "erneut",
    "nachkontrolle", "monitor", "follow up", "reassess", "notify", "review",
)
RISK_TERMS = {
    "Sturzrisiko": ("sturz", "sturzrisiko", "gestuerzt", "gestürzt", "gefallen", "fall risk", "fell"),
    "Schmerz": ("schmerz", "schmerzen", "pain"),
    "Dekubitusrisiko": ("dekubitus", "druckstelle", "pressure sore"),
    "Infektionszeichen": ("fieber", "roetung", "rötung", "eiter", "fever", "infection"),
    "Atemnot": ("atemnot", "kurzatmig", "shortness of breath", "dyspnea"),
    "Blutung": ("blutung", "blutet", "bleeding"),
    "Dehydratationsrisiko": ("trinkt wenig", "dehydriert", "dehydratation", "low fluid intake"),
}


@dataclass(frozen=True)
class StructuringResult:
    title: str
    observation: str
    actions: str
    response: str
    follow_up: str
    risk_flags: list[str]
    confidence: float
    engine: str


def _sentences(transcript: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", transcript.strip())
    if not normalized:
        return []
    protected = re.sub(r"\b([A-ZÄÖÜ])\.(?=\s+\w)", r"\1<initial-dot>", normalized)
    parts = re.split(r"(?<=[.!?])\s+|\s*[;\n]+\s*", protected)
    return [part.replace("<initial-dot>", ".").strip(" -") for part in parts if part.strip(" -")]


def _contains(sentence: str, terms: tuple[str, ...]) -> bool:
    lowered = sentence.casefold()
    return any(term.casefold() in lowered for term in terms)


def _contains_risk_term(text: str, term: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(term.casefold())}(?!\w)", text) is not None


def _join_or_empty(items: list[str], locale: str) -> str:
    return "\n".join(dict.fromkeys(items)) if items else EMPTY_VALUES[locale]


def structure_locally(transcript: str, category: str, locale: str = "de") -> StructuringResult:
    """Create a conservative draft without inventing facts absent from the transcript."""
    locale = locale if locale in CATEGORY_LABELS else "de"
    sentences = _sentences(transcript)
    actions: list[str] = []
    response: list[str] = []
    follow_up: list[str] = []
    observation: list[str] = []

    for sentence in sentences:
        matched = False
        if _contains(sentence, FOLLOW_UP_TERMS):
            follow_up.append(sentence)
            matched = True
        if _contains(sentence, ACTION_TERMS):
            actions.append(sentence)
            matched = True
        if _contains(sentence, RESPONSE_TERMS):
            response.append(sentence)
            matched = True
        if not matched:
            observation.append(sentence)

    # A short dictation may contain only an intervention; keep the source visible
    # as an observation as well so reviewers never lose clinical context.
    if not observation and sentences:
        observation.append(sentences[0])

    lowered = transcript.casefold()
    risk_flags = [
        label for label, keywords in RISK_TERMS.items()
        if any(_contains_risk_term(lowered, keyword) for keyword in keywords)
    ]

    missing_sections = sum(not section for section in (actions, response, follow_up))
    confidence = max(0.45, 0.72 - (missing_sections * 0.06))

    return StructuringResult(
        title=CATEGORY_LABELS[locale].get(category, CATEGORY_LABELS[locale]["general"]),
        observation=_join_or_empty(observation, locale),
        actions=_join_or_empty(actions, locale),
        response=_join_or_empty(response, locale),
        follow_up=_join_or_empty(follow_up, locale),
        risk_flags=risk_flags,
        confidence=round(confidence, 2),
        engine="local-rules",
    )


def _safe_text(value: Any, locale: str) -> str:
    text = str(value or "").strip()
    return text or EMPTY_VALUES[locale]


def parse_ai_result(payload: str, category: str, locale: str) -> StructuringResult:
    data = json.loads(payload)
    labels = CATEGORY_LABELS[locale]
    risks = data.get("risk_flags", [])
    if not isinstance(risks, list):
        risks = []
    return StructuringResult(
        title=_safe_text(data.get("title"), locale) or labels.get(category, labels["general"]),
        observation=_safe_text(data.get("observation"), locale),
        actions=_safe_text(data.get("actions"), locale),
        response=_safe_text(data.get("response"), locale),
        follow_up=_safe_text(data.get("follow_up"), locale),
        risk_flags=[str(item).strip() for item in risks if str(item).strip()],
        confidence=0.88,
        engine="openai",
    )


async def structure_with_openai(
    transcript: str,
    category: str,
    locale: str,
    api_key: str,
    model: str,
) -> StructuringResult:
    """Structure a transcript with OpenAI, falling back safely on any provider error."""
    if not api_key:
        return structure_locally(transcript, category, locale)

    from openai import AsyncOpenAI

    language = "German" if locale == "de" else "English"
    prompt = f"""
You structure nursing dictation into a concise {language} documentation draft.
Never add diagnoses, medication doses, measurements, actions, or outcomes that are
not explicitly present. Preserve uncertainty. Use "{EMPTY_VALUES[locale]}" for
missing information. Return JSON only with these keys: title, observation,
actions, response, follow_up, risk_flags. risk_flags must be a JSON array.
Category: {category}
Transcript: {transcript}
""".strip()

    try:
        client = AsyncOpenAI(api_key=api_key)
        response = await client.chat.completions.create(
            model=model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": "You produce faithful, reviewable clinical documentation drafts."},
                {"role": "user", "content": prompt},
            ],
        )
        content = response.choices[0].message.content or "{}"
        return parse_ai_result(content, category, locale)
    except Exception:
        # The product stays usable during provider outages and never exposes
        # provider details or credentials to the client.
        fallback = structure_locally(transcript, category, locale)
        return StructuringResult(**{**fallback.__dict__, "engine": "local-fallback"})
