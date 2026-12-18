from __future__ import annotations

import argparse
import json

from .agent import SuggestionAgent


def main() -> None:
    parser = argparse.ArgumentParser(prog="suggestion-router")
    parser.add_argument("--case-id", default="case_0001")
    parser.add_argument("--policy", default="full_router")
    args = parser.parse_args()
    agent = SuggestionAgent()
    print(json.dumps(agent.decide_by_id(args.case_id, args.policy), indent=2))


if __name__ == "__main__":
    main()
