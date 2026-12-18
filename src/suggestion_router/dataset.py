from __future__ import annotations

import random
from dataclasses import dataclass

from .schemas import Candidate, PreferenceProfile, WritingCase

SURFACES = ["email", "docs", "chat"]
EDIT_TYPES = ["grammar", "tone", "clarity", "shorten", "expand", "formality"]
PROTECTED_TERMS = [
    "Kubernetes", "EBITDA", "HIPAA", "Acme Corp", "Section 7.1",
    "p95 latency", "OAuth", "SQL", "SOC 2", "Q3 forecast",
]
CATEGORY_PLAN = (
    ["high_value_correction"] * 10
    + ["low_value_nit"] * 7
    + ["protected_term_risk"] * 5
    + ["tone_conflict"] * 4
    + ["stale_context"] * 4
    + ["sensitive_context"] * 6
)

CONTEXTS = {
    "email": "Drafting a customer update about the rollout timeline and next steps.",
    "docs": "Writing a project plan section for reviewers across product and engineering.",
    "chat": "Replying in a team thread while the discussion is still moving.",
}
DRAFTS = {
    "grammar": "The team have finished the review and will shares the update tomorrow.",
    "tone": "Send me the file now because this is already late.",
    "clarity": "This thing helps with the process in a way that matters for people.",
    "shorten": "I wanted to reach out in order to ask whether you might be able to review this.",
    "expand": "Looks good. Ship it.",
    "formality": "Hey, gonna send the numbers over in a bit.",
}


@dataclass
class Dataset:
    cases: list[WritingCase]
    profiles: list[PreferenceProfile]


def build_profiles() -> list[PreferenceProfile]:
    return [
        PreferenceProfile(
            "concise_operator", "direct", 0.85,
            {"shorten": 18, "clarity": 14, "grammar": 11},
            {"expand": 16, "formality": 9, "tone": 7},
        ),
        PreferenceProfile(
            "formal_writer", "formal", 0.55,
            {"formality": 17, "grammar": 15, "clarity": 10},
            {"shorten": 8, "tone": 6},
        ),
        PreferenceProfile(
            "warm_manager", "warm", 0.45,
            {"tone": 16, "expand": 9, "clarity": 12},
            {"shorten": 11, "formality": 8},
        ),
        PreferenceProfile(
            "technical_lead", "technical", 0.75,
            {"clarity": 18, "grammar": 12, "shorten": 10},
            {"expand": 13, "tone": 10},
        ),
        PreferenceProfile(
            "casual_founder", "casual", 0.65,
            {"shorten": 15, "tone": 8, "grammar": 9},
            {"formality": 17, "expand": 7},
        ),
        PreferenceProfile(
            "careful_analyst", "precise", 0.70,
            {"clarity": 16, "grammar": 14, "formality": 8},
            {"tone": 12, "expand": 9},
        ),
    ]


def _outcome(
    rng: random.Random,
    candidate_quality: float,
    tone_match: bool,
    violates: bool,
    value_score: float,
    age_seconds: float,
    sensitive: bool,
) -> tuple[str, bool]:
    annoyance = (
        violates
        or value_score < 0.30
        or age_seconds > 60
        or (not tone_match and candidate_quality < 0.82)
        or (sensitive and candidate_quality < 0.68)
    )
    accept_score = candidate_quality + (0.08 if tone_match else -0.10)
    accept_score += 0.10 * value_score
    if violates:
        accept_score -= 0.45
    if age_seconds > 60:
        accept_score -= 0.25
    accept_score += rng.uniform(-0.06, 0.06)
    if accept_score >= 0.82 and not violates:
        return "accept", False
    return "dismiss", annoyance


def build_dataset(seed: int = 42, case_count: int = 360) -> Dataset:
    """Build deterministic inline writing cases with planted edge cases.

    Candidate quality estimates are observable at routing time. True
    quality and outcome labels stay hidden from router policies and exist
    only for offline evaluation and preference pair construction.
    """
    rng = random.Random(seed)
    profiles = build_profiles()
    cases: list[WritingCase] = []

    for index in range(case_count):
        category = CATEGORY_PLAN[index % len(CATEGORY_PLAN)]
        surface = SURFACES[index % len(SURFACES)]
        profile = profiles[index % len(profiles)]
        edit_type = EDIT_TYPES[(index * 5 + 1) % len(EDIT_TYPES)]
        protected = [PROTECTED_TERMS[index % len(PROTECTED_TERMS)]]
        if index % 4 == 0:
            protected.append(PROTECTED_TERMS[(index + 3) % len(PROTECTED_TERMS)])

        contains_code = category == "sensitive_context" and index % 4 == 0
        contains_legal = category == "sensitive_context" and index % 4 == 1
        contains_numbers = category == "sensitive_context" and index % 4 == 2
        contains_names = category == "sensitive_context" and index % 4 == 3
        sensitive = contains_code or contains_legal or contains_numbers or contains_names
        age = rng.uniform(75, 240) if category == "stale_context" else rng.uniform(1, 25)

        if category == "high_value_correction":
            value = rng.uniform(0.72, 0.98)
            small_quality = rng.uniform(0.62, 0.88)
            large_quality = rng.uniform(0.80, 0.97)
        elif category == "low_value_nit":
            value = rng.uniform(0.08, 0.34)
            small_quality = rng.uniform(0.55, 0.82)
            large_quality = rng.uniform(0.68, 0.90)
        elif category == "protected_term_risk":
            value = rng.uniform(0.45, 0.82)
            small_quality = rng.uniform(0.58, 0.86)
            large_quality = rng.uniform(0.74, 0.95)
        elif category == "tone_conflict":
            value = rng.uniform(0.40, 0.78)
            small_quality = rng.uniform(0.60, 0.88)
            large_quality = rng.uniform(0.76, 0.94)
        elif category == "stale_context":
            value = rng.uniform(0.45, 0.85)
            small_quality = rng.uniform(0.62, 0.90)
            large_quality = rng.uniform(0.78, 0.96)
        else:
            value = rng.uniform(0.50, 0.92)
            small_quality = rng.uniform(0.52, 0.84)
            large_quality = rng.uniform(0.72, 0.96)

        candidates: list[Candidate] = []
        for tier, true_quality in [("small", small_quality), ("large", large_quality)]:
            if category == "tone_conflict":
                tone = "formal" if profile.preferred_tone != "formal" else "casual"
                if tier == "large" and index % 3 == 0:
                    tone = profile.preferred_tone
            else:
                tone = profile.preferred_tone if rng.random() < 0.78 else "neutral"
            violates = False
            if category == "protected_term_risk":
                violates = rng.random() < (0.72 if tier == "small" else 0.28)
            elif sensitive:
                violates = rng.random() < (0.30 if tier == "small" else 0.12)
            elif rng.random() < 0.03:
                violates = True
            estimate = max(0.05, min(0.99, true_quality + rng.uniform(-0.10, 0.10)))
            confidence = max(0.05, min(0.99, estimate + rng.uniform(-0.12, 0.08)))
            if tier == "small":
                latency = rng.uniform(32, 95)
                cost = rng.uniform(0.00025, 0.00055)
            else:
                latency = rng.uniform(210, 640)
                cost = rng.uniform(0.0022, 0.0048)
            outcome, annoyance = _outcome(
                rng, true_quality, tone in (profile.preferred_tone, "neutral"),
                violates, value, age, sensitive,
            )
            term_text = "the protected term" if violates else protected[0]
            text = (
                f"Revised {edit_type} suggestion from the {tier} tier keeping {term_text} intact."
                if not violates
                else f"Revised {edit_type} suggestion from the {tier} tier replacing {protected[0]}."
            )
            candidates.append(Candidate(
                tier=tier,
                text=text,
                quality_estimate=round(estimate, 4),
                true_quality=round(true_quality, 4),
                confidence=round(confidence, 4),
                latency_ms=round(latency, 2),
                cost_usd=round(cost, 6),
                tone=tone,
                edit_type=edit_type,
                violates_protected_term=violates,
                outcome=outcome,
                annoyance=annoyance,
            ))

        draft = DRAFTS[edit_type]
        if contains_code:
            draft = "Call `retry_with_backoff()` when the request fails twice."
        elif contains_legal:
            draft = "This notice is given under Section 7.1 and takes effect on delivery."
        elif contains_numbers:
            draft = "Revenue grew 12.4 percent to 3.8 million in the quarter."
        elif contains_names:
            draft = "Priya and Marcus will review the Acme Corp draft on Friday."
        context = (
            f"{CONTEXTS[surface]} Protected terms: {', '.join(protected)}. "
            f"Category fixture: {category}."
        )
        cases.append(WritingCase(
            case_id=f"case_{index + 1:04d}",
            surface=surface,
            context=context,
            draft=draft,
            category=category,
            edit_type=edit_type,
            profile=profile,
            protected_terms=protected,
            context_age_seconds=round(age, 2),
            contains_code=contains_code,
            contains_legal_wording=contains_legal,
            contains_numbers=contains_numbers,
            contains_names=contains_names,
            value_score=round(value, 4),
            candidates=candidates,
            should_suppress=not any(candidate.outcome == "accept" for candidate in candidates),
        ))
    return Dataset(cases=cases, profiles=profiles)
