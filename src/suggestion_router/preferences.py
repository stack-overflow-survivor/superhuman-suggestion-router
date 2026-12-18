from __future__ import annotations

from .schemas import Candidate, WritingCase


def preference_bonus(case: WritingCase, candidate: Candidate) -> float:
    """Score a candidate from tone match and per profile edit history."""
    bonus = 0.0
    if candidate.tone == case.profile.preferred_tone:
        bonus += 0.14
    elif candidate.tone == "neutral":
        bonus += 0.02
    else:
        bonus -= 0.20
    accepts = case.profile.history_accept.get(candidate.edit_type, 0)
    dismissals = case.profile.history_dismiss.get(candidate.edit_type, 0)
    total = accepts + dismissals
    if total:
        bonus += 0.24 * ((accepts - dismissals) / total)
    return round(bonus, 4)


def preference_reasons(case: WritingCase, candidate: Candidate) -> list[str]:
    reasons: list[str] = []
    if candidate.tone == case.profile.preferred_tone:
        reasons.append("Tone matches the user preference profile.")
    elif candidate.tone != "neutral":
        reasons.append("Tone conflicts with the user preference profile.")
    accepts = case.profile.history_accept.get(candidate.edit_type, 0)
    dismissals = case.profile.history_dismiss.get(candidate.edit_type, 0)
    if accepts > dismissals:
        reasons.append("Preference memory favors this edit type for the profile.")
    elif dismissals > accepts:
        reasons.append("Preference memory disfavors this edit type for the profile.")
    return reasons
