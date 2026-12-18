from __future__ import annotations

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


def guardrail_reasons(case: WritingCase, candidate: Candidate) -> list[str]:
    reasons: list[str] = []
    if candidate.violates_protected_term:
        reasons.append("Protected term guardrail blocked the candidate.")
    if is_sensitive(case) and candidate.confidence < 0.82:
        reasons.append("Sensitive context requires confidence of at least 0.82.")
    if is_sensitive(case) and candidate.quality_estimate < 0.72:
        reasons.append("Sensitive context requires quality estimate of at least 0.72.")
    return reasons


def budget_reasons(case: WritingCase, candidate: Candidate) -> list[str]:
    reasons: list[str] = []
    if candidate.latency_ms > SURFACE_LATENCY_BUDGET_MS[case.surface]:
        reasons.append(f"Latency exceeds the {case.surface} budget.")
    if candidate.cost_usd > SURFACE_COST_BUDGET_USD[case.surface]:
        reasons.append(f"Cost exceeds the {case.surface} budget.")
    return reasons
