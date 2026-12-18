from __future__ import annotations

from .guardrails import budget_reasons, guardrail_reasons, is_sensitive
from .preferences import preference_bonus, preference_reasons
from .schemas import Candidate, Decision, WritingCase

ROUTER_LATENCY_MS = 4.0
CONFIDENCE_THRESHOLD = 0.70


def utility(case: WritingCase, candidate: Candidate, use_preference: bool = True, penalize_violation: bool = True) -> float:
    score = 0.62 * candidate.quality_estimate + 0.28 * candidate.confidence
    score += 0.22 * case.value_score
    if use_preference:
        score += preference_bonus(case, candidate)
    score -= min(candidate.latency_ms, 700) / 700 * 0.06
    score -= min(candidate.cost_usd, 0.005) / 0.005 * 0.05
    if candidate.violates_protected_term and penalize_violation:
        score -= 0.60
    return round(score, 4)


def _decision(
    case: WritingCase,
    policy: str,
    action: str,
    candidate: Candidate | None,
    reasons: list[str],
    score: float,
) -> Decision:
    incurred = candidate if action in ("show", "defer") else None
    return Decision(
        case_id=case.case_id,
        policy=policy,
        action=action,
        tier=candidate.tier if candidate else None,
        candidate_text=candidate.text if candidate and action != "suppress" else None,
        reasons=reasons,
        utility=score,
        latency_ms=round(ROUTER_LATENCY_MS + (incurred.latency_ms if incurred else 0.0), 2),
        cost_usd=round(incurred.cost_usd if incurred else 0.0, 6),
    )


def route_case(
    case: WritingCase,
    policy: str = "full_router",
    use_preference: bool = True,
    use_guardrail: bool = True,
    use_budget: bool = True,
) -> Decision:
    """Route one writing case with a named policy and explicit reasons."""
    if policy in ("always_small", "always_large"):
        tier = "small" if policy == "always_small" else "large"
        candidate = case.candidate(tier)
        return _decision(
            case, policy, "show", candidate,
            [f"Baseline always shows the {tier} tier."],
            utility(case, candidate, use_preference=False),
        )

    if policy == "confidence_threshold":
        candidate = max(case.candidates, key=lambda item: item.confidence)
        if candidate.confidence >= CONFIDENCE_THRESHOLD:
            return _decision(
                case, policy, "show", candidate,
                ["Highest confidence candidate clears the fixed threshold."],
                utility(case, candidate, use_preference=False),
            )
        return _decision(
            case, policy, "suppress", candidate,
            ["No candidate clears the fixed confidence threshold."],
            utility(case, candidate, use_preference=False),
        )

    if policy != "full_router":
        raise ValueError(f"Unknown policy: {policy}")

    reasons: list[str] = []
    if case.context_age_seconds > 90:
        best = max(case.candidates, key=lambda item: utility(case, item, use_preference, use_guardrail))
        return _decision(
            case, policy, "suppress", best,
            ["Context is stale, so the suggestion is suppressed."],
            utility(case, best, use_preference, use_guardrail),
        )
    if case.context_age_seconds > 45:
        reasons.append("Context is aging, so only a strong candidate may defer.")

    scored: list[tuple[float, Candidate, list[str]]] = []
    blocked: list[str] = []
    for candidate in case.candidates:
        candidate_reasons = preference_reasons(case, candidate) if use_preference else []
        guard = guardrail_reasons(case, candidate) if use_guardrail else []
        budget = budget_reasons(case, candidate) if use_budget else []
        if guard:
            blocked.extend(f"{candidate.tier} tier: {reason}" for reason in guard)
            continue
        score = utility(case, candidate, use_preference, use_guardrail)
        if budget:
            candidate_reasons.extend(budget)
            score -= 0.03 * len(budget)
        scored.append((score, candidate, candidate_reasons))

    if not scored:
        best = max(case.candidates, key=lambda item: utility(case, item, use_preference, use_guardrail))
        return _decision(
            case, policy, "suppress", best,
            blocked or ["Every candidate failed a guardrail."],
            utility(case, best, use_preference, use_guardrail),
        )

    scored.sort(key=lambda item: item[0], reverse=True)
    score, candidate, candidate_reasons = scored[0]
    reasons.extend(candidate_reasons)
    reasons.extend(blocked)
    threshold = 0.52 + 0.10 * case.profile.annoyance_sensitivity
    if is_sensitive(case):
        threshold += 0.04
        reasons.append("Sensitive context raises the show threshold.")
    if case.value_score < 0.32:
        threshold += 0.09
        reasons.append("Low value edit raises the show threshold.")

    budget = budget_reasons(case, candidate) if use_budget else []
    if score >= threshold and budget and case.surface == "chat" and case.value_score >= 0.65:
        reasons.append("Strong candidate defers until a typing pause because chat latency is tight.")
        return _decision(case, policy, "defer", candidate, reasons, score)
    if score >= threshold:
        if budget:
            reasons.append("Utility clears the show threshold and accepts a measured budget breach.")
        else:
            reasons.append("Utility clears the profile aware show threshold within budget.")
        return _decision(case, policy, "show", candidate, reasons, score)
    reasons.append("Utility stays below the profile aware show threshold.")
    return _decision(case, policy, "suppress", candidate, reasons, score)
