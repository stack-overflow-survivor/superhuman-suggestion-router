from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Candidate:
    tier: str
    text: str
    quality_estimate: float
    true_quality: float
    confidence: float
    latency_ms: float
    cost_usd: float
    tone: str
    edit_type: str
    violates_protected_term: bool = False
    outcome: str = "dismiss"
    annoyance: bool = False

    def to_dict(self, include_labels: bool = True) -> dict[str, Any]:
        data = asdict(self)
        if not include_labels:
            data.pop("true_quality", None)
            data.pop("outcome", None)
            data.pop("annoyance", None)
        return data


@dataclass
class PreferenceProfile:
    profile_id: str
    preferred_tone: str
    annoyance_sensitivity: float
    history_accept: dict[str, int] = field(default_factory=dict)
    history_dismiss: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class WritingCase:
    case_id: str
    surface: str
    context: str
    draft: str
    category: str
    edit_type: str
    profile: PreferenceProfile
    protected_terms: list[str]
    context_age_seconds: float
    contains_code: bool
    contains_legal_wording: bool
    contains_numbers: bool
    contains_names: bool
    value_score: float
    candidates: list[Candidate]
    should_suppress: bool

    def to_dict(self, include_labels: bool = True) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "surface": self.surface,
            "context": self.context,
            "draft": self.draft,
            "category": self.category,
            "edit_type": self.edit_type,
            "profile": self.profile.to_dict(),
            "protected_terms": self.protected_terms,
            "context_age_seconds": self.context_age_seconds,
            "contains_code": self.contains_code,
            "contains_legal_wording": self.contains_legal_wording,
            "contains_numbers": self.contains_numbers,
            "contains_names": self.contains_names,
            "value_score": self.value_score,
            "candidates": [candidate.to_dict(include_labels) for candidate in self.candidates],
            "should_suppress": self.should_suppress if include_labels else None,
        }

    def candidate(self, tier: str) -> Candidate:
        for candidate in self.candidates:
            if candidate.tier == tier:
                return candidate
        raise KeyError(tier)


@dataclass
class Decision:
    case_id: str
    policy: str
    action: str
    tier: str | None
    candidate_text: str | None
    reasons: list[str]
    utility: float
    latency_ms: float
    cost_usd: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
