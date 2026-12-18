from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .schemas import Decision


class SuggestionStore:
    """SQLite store for routing decisions and preference events."""

    def __init__(self, path: str | Path = ":memory:"):
        self.connection = sqlite3.connect(str(path))
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS decisions (case_id TEXT, policy TEXT, payload TEXT)"
        )
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS preference_events "
            "(profile_id TEXT, edit_type TEXT, outcome TEXT)"
        )

    def save_decisions(self, decisions: list[Decision]) -> None:
        self.connection.executemany(
            "INSERT INTO decisions VALUES (?, ?, ?)",
            [(item.case_id, item.policy, json.dumps(item.to_dict())) for item in decisions],
        )
        self.connection.commit()

    def record_preference_event(self, profile_id: str, edit_type: str, outcome: str) -> None:
        self.connection.execute(
            "INSERT INTO preference_events VALUES (?, ?, ?)",
            (profile_id, edit_type, outcome),
        )
        self.connection.commit()

    def counts(self) -> dict[str, int]:
        decisions = self.connection.execute("SELECT COUNT(*) FROM decisions").fetchone()[0]
        events = self.connection.execute("SELECT COUNT(*) FROM preference_events").fetchone()[0]
        return {"decisions": decisions, "preference_events": events}
