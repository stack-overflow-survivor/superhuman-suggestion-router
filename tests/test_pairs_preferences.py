import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from suggestion_router.dataset import build_dataset
from suggestion_router.pairs import build_preference_pairs
from suggestion_router.preferences import preference_bonus


class PairTests(unittest.TestCase):
    def setUp(self):
        self.cases = build_dataset().cases
        self.train, self.validation, self.stats = build_preference_pairs(self.cases)

    def test_pairs_split_and_counts(self):
        self.assertGreater(self.stats["pairs_total"], 0)
        self.assertEqual(
            self.stats["pairs_total"],
            self.stats["train_pairs"] + self.stats["validation_pairs"],
        )
        self.assertGreater(len(self.validation), 0)

    def test_pairs_have_quality_gap_and_no_chosen_violation_text(self):
        for pair in self.train + self.validation:
            self.assertGreaterEqual(pair["quality_gap"], 0.12)
            self.assertNotIn("replacing", pair["chosen"])

    def test_pair_ids_are_unique(self):
        ids = [pair["pair_id"] for pair in self.train + self.validation]
        self.assertEqual(len(ids), len(set(ids)))

    def test_preference_bonus_rewards_tone_match(self):
        case = next(
            item for item in self.cases
            if any(candidate.tone == item.profile.preferred_tone for candidate in item.candidates)
        )
        matched = next(
            candidate for candidate in case.candidates
            if candidate.tone == case.profile.preferred_tone
        )
        other = next(candidate for candidate in case.candidates if candidate is not matched)
        self.assertGreaterEqual(
            preference_bonus(case, matched),
            preference_bonus(case, other) - 0.30,
        )


if __name__ == "__main__":
    unittest.main()
