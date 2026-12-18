from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from suggestion_router.dataset import build_dataset
from suggestion_router.pairs import build_preference_pairs


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


def main() -> None:
    dataset = build_dataset()
    fixtures = ROOT / "data" / "fixtures"
    fixtures.mkdir(parents=True, exist_ok=True)
    write_jsonl(fixtures / "cases.jsonl", [case.to_dict() for case in dataset.cases])
    write_jsonl(fixtures / "profiles.jsonl", [profile.to_dict() for profile in dataset.profiles])
    train, validation, stats = build_preference_pairs(dataset.cases)
    write_jsonl(fixtures / "preference_pairs_train.jsonl", train)
    write_jsonl(fixtures / "preference_pairs_validation.jsonl", validation)
    print(
        f"Wrote {len(dataset.cases)} cases, {stats['train_pairs']} train pairs, "
        f"and {stats['validation_pairs']} validation pairs."
    )


if __name__ == "__main__":
    main()
