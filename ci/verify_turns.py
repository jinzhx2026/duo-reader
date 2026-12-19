"""Require real drags with both printed textures and a cancelled landing."""
from pathlib import Path
import json
import sys


def verify(rows, spread, *, center_return=False):
    step = 2 if spread else 1
    expected = [step, None, step*2, step, 0, step, step*2, step]
    if len(rows) != len(expected):
        raise ValueError(f"expected eight releases, got {rows}")
    base = 0
    for i, (row, target) in enumerate(zip(rows, expected)):
        if row["spread"] != spread or row["base"] != base or row["target"] != target:
            raise ValueError(f"wrong landing {row}")
        if not row["printed"] or not (0.02 < abs(row["drag"]) <= 1):
            raise ValueError(f"missing curl {row}")
        if (row["drag"] > 0) != (i in [0, 1, 2, 5, 6]):
            raise ValueError(f"wrong direction {row}")
        if center_return and i == 4:
            if abs(row["grab"] - 0.5) > 0.08:
                raise ValueError(f"missed center of paper {row}")
        elif (row["grab"] > 0.5) != (i in [0, 3, 5, 6, 7]):
            raise ValueError(f"wrong corner {row}")
        if target is not None:
            base = target


if __name__ == "__main__":
    data = Path("shelf/turns.jsonl").read_text().splitlines()
    verify([json.loads(line) for line in data], sys.argv[1] == "spread", center_return=True)
    print("Both corners, center grip, short cancellation and two reverse landings passed")
