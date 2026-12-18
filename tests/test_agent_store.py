import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from suggestion_router.agent import SuggestionAgent
from suggestion_router.router import route_case
from suggestion_router.store import SuggestionStore


class AgentStoreTests(unittest.TestCase):
    def setUp(self):
        self.agent = SuggestionAgent()

    def test_agent_decision_has_trace(self):
        result = self.agent.decide_by_id("case_0001")
        self.assertIn("decision:" + result["action"], result["tool_trace"])
        self.assertTrue(result["reasons"])

    def test_unknown_case_raises(self):
        with self.assertRaises(KeyError):
            self.agent.decide_by_id("case_9999")

    def test_store_counts(self):
        store = SuggestionStore()
        decisions = [route_case(case) for case in self.agent.dataset.cases[:10]]
        store.save_decisions(decisions)
        store.record_preference_event("concise_operator", "shorten", "accept")
        self.assertEqual(store.counts(), {"decisions": 10, "preference_events": 1})

    def test_pair_stats_from_agent(self):
        stats = self.agent.preference_pair_stats()
        self.assertGreater(stats["pairs_total"], 0)


if __name__ == "__main__":
    unittest.main()
