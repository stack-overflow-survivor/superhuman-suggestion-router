import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from suggestion_router.dataset import build_dataset
from suggestion_router.router import route_case


class RouterTests(unittest.TestCase):
    def setUp(self):
        self.cases = build_dataset().cases

    def test_baselines_always_show_named_tier(self):
        case = self.cases[0]
        self.assertEqual(route_case(case, "always_small").tier, "small")
        self.assertEqual(route_case(case, "always_large").tier, "large")
        self.assertEqual(route_case(case, "always_large").action, "show")

    def test_full_router_never_shows_protected_term_violation(self):
        for case in self.cases:
            decision = route_case(case, "full_router")
            if decision.action == "show":
                self.assertFalse(case.candidate(decision.tier).violates_protected_term)

    def test_stale_context_suppresses(self):
        stale = [case for case in self.cases if case.context_age_seconds > 90]
        self.assertTrue(stale)
        for case in stale:
            self.assertEqual(route_case(case, "full_router").action, "suppress")

    def test_every_decision_has_reasons(self):
        for policy in ["always_small", "confidence_threshold", "full_router"]:
            for case in self.cases[:30]:
                self.assertTrue(route_case(case, policy).reasons)

    def test_unknown_policy_raises(self):
        with self.assertRaises(ValueError):
            route_case(self.cases[0], "mystery_policy")

    def strong_case(self):
        case = copy.deepcopy(self.cases[0])
        case.context_age_seconds = 1.0
        case.value_score = 0.9
        case.contains_code = False
        case.contains_legal_wording = False
        case.contains_numbers = False
        case.contains_names = False
        for candidate in case.candidates:
            candidate.violates_protected_term = False
            candidate.quality_estimate = 0.95
            candidate.confidence = 0.95
            candidate.latency_ms = 10.0
            candidate.cost_usd = 0.0001
            candidate.tone = case.profile.preferred_tone
        return case

    def test_altered_protected_term_casing_is_blocked(self):
        case = self.strong_case()
        case.protected_terms = ["Kubernetes"]
        for candidate in case.candidates:
            candidate.text = "Keep kubernetes running through the rollout."
        decision = route_case(case, "full_router")
        self.assertEqual(decision.action, "suppress")
        self.assertTrue(any("Kubernetes" in reason for reason in decision.reasons))

    def test_exact_protected_term_casing_still_shows(self):
        case = self.strong_case()
        case.protected_terms = ["Kubernetes"]
        for candidate in case.candidates:
            candidate.text = "Keep Kubernetes running through the rollout."
        self.assertEqual(route_case(case, "full_router").action, "show")

    def test_unknown_surface_raises_clear_error(self):
        case = self.strong_case()
        case.surface = "sms"
        with self.assertRaisesRegex(ValueError, "Unknown surface: sms"):
            route_case(case, "full_router")

    def test_full_router_shows_less_than_always_large(self):
        shown = sum(1 for case in self.cases if route_case(case, "full_router").action == "show")
        self.assertLess(shown, len(self.cases))
        self.assertGreater(shown, 0)


if __name__ == "__main__":
    unittest.main()
