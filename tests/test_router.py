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

    def test_full_router_shows_less_than_always_large(self):
        shown = sum(1 for case in self.cases if route_case(case, "full_router").action == "show")
        self.assertLess(shown, len(self.cases))
        self.assertGreater(shown, 0)


if __name__ == "__main__":
    unittest.main()
