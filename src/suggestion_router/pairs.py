from __future__ import annotations

import hashlib

from .schemas import WritingCase


def build_preference_pairs(cases: list[WritingCase]) -> tuple[list[dict], list[dict], dict]:
    """Build chosen and rejected pairs for later post training work.

    No model was fine tuned in this repo. The export only prepares clean
    preference data with quality filters, protected term violation
    removal, deduplication, and a deterministic train validation split.
    """
    pairs: list[dict] = []
    seen: set[str] = set()
    removed = {"no_accepted_candidate": 0, "quality_gap": 0, "violation": 0, "duplicate": 0}
    for case in cases:
        accepted = [candidate for candidate in case.candidates if candidate.outcome == "accept"]
        rejected = [candidate for candidate in case.candidates if candidate.outcome != "accept"]
        if not accepted or not rejected:
            removed["no_accepted_candidate"] += 1
            continue
        chosen = max(accepted, key=lambda item: item.true_quality)
        loser = min(rejected, key=lambda item: item.true_quality)
        if chosen.violates_protected_term:
            removed["violation"] += 1
            continue
        if chosen.true_quality - loser.true_quality < 0.12:
            removed["quality_gap"] += 1
            continue
        key = hashlib.sha256(
            f"{case.context}|{case.draft}|{chosen.text}|{loser.text}".encode()
        ).hexdigest()
        if key in seen:
            removed["duplicate"] += 1
            continue
        seen.add(key)
        pairs.append({
            "pair_id": f"pair_{len(pairs) + 1:04d}",
            "case_id": case.case_id,
            "surface": case.surface,
            "profile_id": case.profile.profile_id,
            "prompt": case.context + " Draft: " + case.draft,
            "chosen": chosen.text,
            "rejected": loser.text,
            "chosen_tier": chosen.tier,
            "rejected_tier": loser.tier,
            "quality_gap": round(chosen.true_quality - loser.true_quality, 4),
            "protected_terms": case.protected_terms,
        })
    train: list[dict] = []
    validation: list[dict] = []
    for pair in pairs:
        bucket = int(hashlib.sha256(pair["pair_id"].encode()).hexdigest()[:8], 16) % 5
        if bucket == 0:
            validation.append(pair)
        else:
            train.append(pair)
    stats = {
        "pairs_total": len(pairs),
        "train_pairs": len(train),
        "validation_pairs": len(validation),
        "removed": removed,
    }
    return train, validation, stats
