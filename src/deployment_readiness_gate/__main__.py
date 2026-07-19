from __future__ import annotations

import argparse
import json
from pathlib import Path

from .engine import analyze


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate a release evidence bundle.")
    parser.add_argument("evidence", type=Path, help="Path to release evidence JSON")
    args = parser.parse_args()
    payload = json.loads(args.evidence.read_text(encoding="utf-8"))
    print(json.dumps(analyze(payload), indent=2))


if __name__ == "__main__":
    main()
