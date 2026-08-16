'''Documentation quality and shift handover domain logic.'''

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable


MISSING_VALUES = {
    '', '-', 'nicht erwaehnt', 'nicht erwähnt', 'not mentioned', 'keine angabe', 'n/a'
}
VAGUE_TERMS = (
    'alles gut', 'wie immer', 'unauffaellig', 'unauffällig', 'normal',
    'schlecht', 'auffaellig', 'auffällig', 'irgendwie', 'usual', 'fine',
)
NEGATIVE_TERMS = (
    'verschlechtert', 'verweigert', 'nicht vertragen', 'akut', 'stark',
    'blutung', 'atemnot', 'fieber', 'fell', 'declined', 'worsened',
    'severe', 'bleeding', 'dyspnea', 'fever',
)
HIGH_RISK_FLAGS = {
    'sturzrisiko', 'infektionszeichen', 'atemnot', 'blutung',
    'dehydratationsrisiko', 'fall risk', 'infection', 'dyspnea', 'bleeding',
}


@dataclass(frozen=True)
class QualityCheck:
    key: str
    label: str
    status: str
    points: int
    max_points: int
    message: str


@dataclass(frozen=True)
class AuditResult:
    score: int
    level: str
    checks: list[QualityCheck]
    recommendations: list[str]


def _present(value: str | None) -> bool:
    return (value or '').strip().casefold() not in MISSING_VALUES


def _contains(text: str, terms: Iterable[str]) -> bool:
    lowered = text.casefold()
    return any(term.casefold() in lowered for term in terms)


def _check(key: str, label: str, passed: bool, points: int, ok: str, issue: str, warn: bool = False) -> QualityCheck:
    status = 'pass' if passed else ('warn' if warn else 'fail')
    awarded = points if passed else (points // 2 if warn else 0)
    return QualityCheck(key, label, status, awarded, points, ok if passed else issue)


def audit_documentation(
    *,
    resident_reference: str | None,
    documented_at: datetime | None,
    observation: str,
    actions: str,
    response: str,
    follow_up: str,
    risk_flags: list[str],
    locale: str = 'de',
) -> AuditResult:
    '''Evaluate a draft conservatively against practical documentation principles.'''
    german = locale == 'de'
    combined = ' '.join((observation, actions, response, follow_up))
    checks: list[QualityCheck] = []

    has_observation = _present(observation)
    has_action_or_plan = _present(actions) or _present(follow_up)
    checks.append(_check(
        'completeness', 'Vollstaendigkeit' if german else 'Completeness',
        has_observation and has_action_or_plan, 25,
        'Beobachtung und Massnahme/Vorgehen sind dokumentiert.' if german else 'Observation and action/follow-up are documented.',
        'Beobachtung oder Massnahme/weiteres Vorgehen fehlt.' if german else 'Observation or action/follow-up is missing.',
        warn=has_observation,
    ))

    vague = [term for term in VAGUE_TERMS if term in combined.casefold()]
    has_specific_detail = bool(re.search(r'\b\d+(?:[.,]\d+)?\b|\b(rechts|links|right|left)\b', combined.casefold()))
    objective = not vague or has_specific_detail
    checks.append(_check(
        'objectivity', 'Objektivitaet' if german else 'Objectivity', objective, 20,
        'Formulierung ist beobachtungsnah.' if german else 'Wording is observation-based.',
        ('Vage Begriffe praezisieren: ' if german else 'Clarify vague wording: ') + ', '.join(vague),
        warn=bool(vague),
    ))

    word_count = len(combined.split())
    understandable = 8 <= word_count <= 220 and not re.search(r'\b(?:etc|usw)\.?\b', combined.casefold())
    checks.append(_check(
        'clarity', 'Verstaendlichkeit' if german else 'Clarity', understandable, 15,
        'Der Eintrag ist knapp und nachvollziehbar.' if german else 'The entry is concise and understandable.',
        'Eintrag ist zu knapp, zu lang oder enthaelt unklare Sammelbegriffe.' if german else 'The entry is too short, too long, or uses unclear catch-all terms.',
        warn=word_count >= 4,
    ))

    now = datetime.now(timezone.utc)
    if documented_at and documented_at.tzinfo is None:
        documented_at = documented_at.replace(tzinfo=timezone.utc)
    age_hours = (now - documented_at).total_seconds() / 3600 if documented_at else None
    timely = age_hours is not None and -0.1 <= age_hours <= 24
    checks.append(_check(
        'timeliness', 'Zeitnaehe' if german else 'Timeliness', timely, 15,
        'Zeitpunkt liegt innerhalb der letzten 24 Stunden.' if german else 'Timestamp is within the last 24 hours.',
        'Zeitpunkt fehlt, liegt in der Zukunft oder ist aelter als 24 Stunden.' if german else 'Timestamp is missing, in the future, or older than 24 hours.',
        warn=age_hours is not None and -1 <= age_hours <= 72,
    ))

    individual = _present(resident_reference) and len(observation.split()) >= 5
    checks.append(_check(
        'individuality', 'Individualisierung' if german else 'Individualisation', individual, 10,
        'Bewohnerbezug und individuelle Beobachtung sind vorhanden.' if german else 'Resident reference and individual observation are present.',
        'Bewohnerbezug oder individuelle Beobachtung ergaenzen.' if german else 'Add a resident reference or individual observation.',
        warn=_present(resident_reference) or len(observation.split()) >= 5,
    ))

    unresolved_risk = bool({flag.casefold() for flag in risk_flags} & HIGH_RISK_FLAGS) and not _present(follow_up)
    traceable = (_present(actions) and _present(response)) or (_present(follow_up) and not unresolved_risk)
    checks.append(_check(
        'traceability', 'Nachvollziehbarkeit' if german else 'Traceability', traceable, 15,
        'Massnahme und Wirkung bzw. weiteres Vorgehen sind nachvollziehbar.' if german else 'Action and outcome or follow-up are traceable.',
        'Wirkung oder weiteres Vorgehen ergaenzen; Risiken duerfen nicht offen bleiben.' if german else 'Add an outcome or follow-up; risks must not remain unresolved.',
        warn=_present(actions) or _present(follow_up),
    ))

    score = sum(check.points for check in checks)
    level = 'ready' if score >= 85 and not unresolved_risk else ('review' if score >= 60 else 'critical')
    recommendations = [check.message for check in checks if check.status != 'pass']
    if unresolved_risk:
        recommendations.insert(0, 'Risikohinweis benoetigt ein dokumentiertes weiteres Vorgehen.' if german else 'A risk flag requires documented follow-up.')
    return AuditResult(score=score, level=level, checks=checks, recommendations=list(dict.fromkeys(recommendations)))


def handover_priority(observation: str, follow_up: str, risk_flags: list[str]) -> str:
    flags = {flag.casefold() for flag in risk_flags}
    if flags & HIGH_RISK_FLAGS or _contains(f'{observation} {follow_up}', NEGATIVE_TERMS):
        return 'urgent'
    if flags or _present(follow_up):
        return 'watch'
    return 'routine'
