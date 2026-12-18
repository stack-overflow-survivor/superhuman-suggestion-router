from __future__ import annotations

import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "evals"))

from baselines import VARIANTS, run_variant
from suggestion_router.dataset import build_dataset
from suggestion_router.pairs import build_preference_pairs


def percentile(values: list[float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round(fraction * (len(ordered) - 1))))
    return round(ordered[index], 2)


def score_variant(cases, variant: str) -> dict:
    decisions = run_variant(cases, variant)
    shown = []
    suppressed = []
    for case, decision in zip(cases, decisions):
        if decision.action == "show":
            shown.append((case, decision, case.candidate(decision.tier)))
        elif decision.action == "suppress":
            suppressed.append((case, decision))
    accepted = sum(1 for _case, _decision, candidate in shown if candidate.outcome == "accept")
    annoyed = sum(1 for _case, _decision, candidate in shown if candidate.annoyance)
    violations = sum(
        1 for _case, _decision, candidate in shown if candidate.violates_protected_term
    )
    correct_suppression = sum(1 for case, _decision in suppressed if case.should_suppress)
    latencies = [decision.latency_ms for decision in decisions]
    total_cost = sum(decision.cost_usd for decision in decisions)
    return {
        "shown": len(shown),
        "deferred": sum(1 for decision in decisions if decision.action == "defer"),
        "suppressed": sum(1 for decision in decisions if decision.action == "suppress"),
        "accept_rate": round(accepted / max(len(shown), 1), 4),
        "annoyance_rate": round(annoyed / max(len(shown), 1), 4),
        "protected_term_violation_rate": round(violations / max(len(shown), 1), 4),
        "quality_score": round(
            statistics.mean([candidate.true_quality for _c, _d, candidate in shown]), 4
        ) if shown else 0.0,
        "suppression_precision": round(correct_suppression / max(len(suppressed), 1), 4),
        "latency_p50_ms": percentile(latencies, 0.50),
        "latency_p95_ms": percentile(latencies, 0.95),
        "cost_per_1000_suggestions_usd": round(total_cost / len(cases) * 1000, 4),
    }


def main() -> None:
    dataset = build_dataset()
    _train, _validation, pair_stats = build_preference_pairs(dataset.cases)
    report = {
        "dataset": {
            "cases": len(dataset.cases),
            "profiles": len(dataset.profiles),
            "surfaces": dict(Counter(case.surface for case in dataset.cases)),
            "categories": dict(Counter(case.category for case in dataset.cases)),
            "candidates": sum(len(case.candidates) for case in dataset.cases),
            "should_suppress_cases": sum(1 for case in dataset.cases if case.should_suppress),
        },
        "preference_pairs": pair_stats,
        "variants": {
            variant: score_variant(dataset.cases, variant) for variant in VARIANTS
        },
    }
    output = ROOT / "evals" / "report.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
