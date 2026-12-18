from __future__ import annotations

import re

from .schemas import Candidate, WritingCase

SURFACE_LATENCY_BUDGET_MS = {"chat": 140.0, "email": 300.0, "docs": 450.0}
SURFACE_COST_BUDGET_USD = {"chat": 0.0012, "email": 0.0030, "docs": 0.0040}


def is_sensitive(case: WritingCase) -> bool:
    return (
        case.contains_code
        or case.contains_legal_wording
        or case.contains_numbers
        or case.contains_names
    )


def altered_protected_terms(case: WritingCase, candidate: Candidate) -> list[str]:
    """Protected terms whose spelling or casing changed in the candidate text.

    The violation flag on a candidate is supplied by the caller, so the
    guardrail also reads the text itself. A term that only appears with
    different casing, such as a lowercased product name, counts as altered
    even when the flag is unset. A term that is absent is not judged here,
    since a suggestion may legitimately cover only part of a draft.
    """
    altered: list[str] = []
    for term in case.protected_terms:
        if not term.strip():
            continue
        pattern = re.compile(
            r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])",
            re.IGNORECASE,
        )
        if any(match.group(0) != term for match in pattern.finditer(candidate.text)):
            altered.append(term)
    return altered


def guardrail_reasons(case: WritingCase, candidate: Candidate) -> list[str]:
    reasons: list[str] = []
    if candidate.violates_protected_term:
        reasons.append("Protected term guardrail blocked the candidate.")
    for term in altered_protected_terms(case, candidate):
        reasons.append(f"Protected term {term} was altered in the candidate text.")
    if is_sensitive(case) and candidate.confidence < 0.82:
        reasons.append("Sensitive context requires confidence of at least 0.82.")
    if is_sensitive(case) and candidate.quality_estimate < 0.72:
        reasons.append("Sensitive context requires quality estimate of at least 0.72.")
    return reasons


def budget_reasons(case: WritingCase, candidate: Candidate) -> list[str]:
    if case.surface not in SURFACE_LATENCY_BUDGET_MS:
        known = ", ".join(sorted(SURFACE_LATENCY_BUDGET_MS))
        raise ValueError(f"Unknown surface: {case.surface}. Expected one of: {known}.")
    reasons: list[str] = []
    if candidate.latency_ms > SURFACE_LATENCY_BUDGET_MS[case.surface]:
        reasons.append(f"Latency exceeds the {case.surface} budget.")
    if candidate.cost_usd > SURFACE_COST_BUDGET_USD[case.surface]:
        reasons.append(f"Cost exceeds the {case.surface} budget.")
    return reasons
