"""Require real drags with both printed textures and a cancelled landing."""
from pathlib import Path
import json
import sys


def verify(rows, spread):
    step = 2 if spread else 1
    expected = [step, None, step*2, step, 0]
    if len(rows) != len(expected):
        raise ValueError(f"expected five releases, got {rows}")
    base = 0
    for i, (row, target) in enumerate(zip(rows, expected)):
        if row["spread"] != spread or row["base"] != base or row["target"] != target:
            raise ValueError(f"wrong landing {row}")
        if not row["printed"] or not (0.02 < abs(row["drag"]) <= 1):
            raise ValueError(f"missing curl {row}")
        if (row["drag"] > 0) != (i < 3) or (row["grab"] > 0.5) != (i in [0, 3]):
            raise ValueError(f"wrong direction or corner {row}")
        if target is not None:
            base = target


if __name__ == "__main__":
    data = Path("shelf/turns.jsonl").read_text().splitlines()
    verify([json.loads(line) for line in data], sys.argv[1] == "spread")
    print("Both corners, short cancellation and two reverse landings passed")
