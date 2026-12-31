"""Read the unmodified DUO-FOLD marker stream; never grant native acceptance."""
import argparse
import math
from pathlib import Path
from uuid import UUID

WINDOWS = (
    ("font", "outer20", "outer22"),
    ("unfold", "beforeOpen", "opened"),
    ("fold", "beforeFold", "folded"),
    ("shelf", "beforeShelf", "shelf22"),
    ("cold", "coldInk", "cold22"),
)
ORDER = tuple(item for name, before, after in WINDOWS for item in
              ((name, "start"), (before, "state"), (after, "state"), (name, "end")))
INNER = {"opened", "beforeFold"}


def require(value, reason):
    if not value:
        raise ValueError(reason)


def validate_state(name, angle, fields):
    parsed = {}
    for pair in fields:
        key, sep, value = pair.partition("=")
        require(sep and key and value and "=" not in value and key not in parsed,
                f"{name}: malformed or duplicate {key}")
        parsed[key] = value
    inner = name in INNER
    expected = dict(source="api", mode="book", anchor="2",
                    status="open" if inner else "closed",
                    axis="vertical" if inner else "none",
                    pages="1,2" if inner else "2",
                    size="951x669" if inner else "466x678")
    for key, value in expected.items():
        require(parsed.get(key) == value, f"{name}: {key}")
    deg = parsed.get("deg", "")
    require(deg.isascii() and deg.isdigit() and 0 <= int(deg) <= 180
            and abs(int(deg) - (180 if inner else 0)) <= 5, f"{name}: degrees")
    require(abs(float(angle) - (math.pi if inner else 0.)) < .05, f"{name}: hinge")
    require(float(parsed.get("seam", "nan")) == (475.5 if inner else 0.),
            f"{name}: seam")


def check(lines):
    previous = -1.
    scope = None
    count = 0
    for line in lines:
        if "DUO-FOLD" not in line:
            continue
        words = line.split()
        require(len(words) >= 5 and words[0] == "DUO-FOLD", "malformed marker")
        _, run_id, name, phase, tick, *more = words
        if scope is None:
            scope = UUID(run_id)
            require(scope.version == 4 and str(scope).upper() == run_id, "bad run ID")
        require(run_id == str(scope).upper(), "mixed attempts")
        require(count < len(ORDER) and ORDER[count] == (name, phase),
                f"unexpected marker {count + 1}: {name} {phase}")
        stamp = float(tick)
        require(math.isfinite(stamp) and stamp > previous and stamp > 0, "clock order")
        previous = stamp
        if phase == "state":
            require(more, f"{name}: missing native state")
            validate_state(name, more[0], more[1:])
        else:
            require(not more, "unexpected extra fields")
        count += 1
    require(count == len(ORDER), "incomplete path")
    return "20 ordered markers only; native, process, installation and visual evidence pending"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    with args.log.open(encoding="utf-8") as stream:
        print(check(stream))
