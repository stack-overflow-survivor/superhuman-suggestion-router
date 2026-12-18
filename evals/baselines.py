from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from suggestion_router.router import route_case
from suggestion_router.schemas import Decision, WritingCase

VARIANTS = {
    "always_large": {"policy": "always_large"},
    "always_small": {"policy": "always_small"},
    "confidence_threshold": {"policy": "confidence_threshold"},
    "full_no_preference": {"policy": "full_router", "use_preference": False},
    "full_no_guardrail": {"policy": "full_router", "use_guardrail": False},
    "full_no_budget": {"policy": "full_router", "use_budget": False},
    "full_router": {"policy": "full_router"},
}


def run_variant(cases: list[WritingCase], variant: str) -> list[Decision]:
    if variant not in VARIANTS:
        raise ValueError(f"Unknown variant: {variant}")
    options = VARIANTS[variant]
    return [route_case(case, **options) for case in cases]
