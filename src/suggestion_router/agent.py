from __future__ import annotations

import time

from .dataset import Dataset, build_dataset
from .pairs import build_preference_pairs
from .router import route_case
from .schemas import WritingCase


class SuggestionAgent:
    """Service layer with a decision trace for every routed case."""

    def __init__(self, dataset: Dataset | None = None):
        self.dataset = dataset or build_dataset()
        self.cases = {case.case_id: case for case in self.dataset.cases}

    def decide(self, case: WritingCase, policy: str = "full_router") -> dict:
        started = time.perf_counter()
        trace = ["load_preference_profile", "check_guardrails", "score_candidates", "apply_budgets"]
        decision = route_case(case, policy=policy)
        trace.append(f"decision:{decision.action}")
        result = decision.to_dict()
        result["surface"] = case.surface
        result["profile_id"] = case.profile.profile_id
        result["category"] = case.category
        result["tool_trace"] = trace
        result["router_latency_ms"] = round((time.perf_counter() - started) * 1000, 3)
        return result

    def decide_by_id(self, case_id: str, policy: str = "full_router") -> dict:
        if case_id not in self.cases:
            raise KeyError(f"Unknown case id: {case_id}")
        return self.decide(self.cases[case_id], policy=policy)

    def preference_pair_stats(self) -> dict:
        _train, _validation, stats = build_preference_pairs(self.dataset.cases)
        return stats
