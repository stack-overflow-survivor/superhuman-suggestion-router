import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from suggestion_router.dataset import build_dataset


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.dataset = build_dataset()

    def test_case_and_candidate_counts(self):
        self.assertEqual(len(self.dataset.cases), 360)
        self.assertEqual(sum(len(case.candidates) for case in self.dataset.cases), 720)

    def test_surfaces_and_categories_cover_edge_cases(self):
        self.assertEqual(set(Counter(case.surface for case in self.dataset.cases)), {"email", "docs", "chat"})
        categories = Counter(case.category for case in self.dataset.cases)
        for category in [
            "high_value_correction", "low_value_nit", "protected_term_risk",
            "tone_conflict", "stale_context", "sensitive_context",
        ]:
            self.assertGreater(categories[category], 0)

    def test_deterministic_seed(self):
        again = build_dataset()
        self.assertEqual(
            [case.to_dict() for case in self.dataset.cases[:5]],
            [case.to_dict() for case in again.cases[:5]],
        )

    def test_sensitive_flags_exist(self):
        self.assertTrue(any(case.contains_code for case in self.dataset.cases))
        self.assertTrue(any(case.contains_legal_wording for case in self.dataset.cases))
        self.assertTrue(any(case.contains_numbers for case in self.dataset.cases))
        self.assertTrue(any(case.contains_names for case in self.dataset.cases))


if __name__ == "__main__":
    unittest.main()
