"""Verify that the original requests still have acceptance criteria and consistent totals."""
from collections import Counter
from pathlib import Path
import re
import sys


def check(text):
    issues, sources = {}, {}
    required = {str(i) for i in range(1, 12)}
    required.update("补翻页 补最近 补分类 补双击 补听书 补书签 补楼层 知识宇宙 前序".split())
    baseline = {f"{g}{n:02}" for g, size in zip("ABCDEF", [9, 12, 7, 10, 7, 5])
                for n in range(1, size + 1)}
    states = "需修复 待开发 部分 待验 通过".split()
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [x.strip() for x in line.strip("|").split("|")]
        key = cells[0]
        if re.fullmatch(r"[A-Z]\d{2,}", key):
            if key in issues or len(cells) != 5 or not all(cells) or cells[1] not in states:
                raise ValueError(f"Duplicate or invalid issue: {line}")
            issues[key] = cells[1]
        elif len(cells) == 2 and key not in ("来源", "---"):
            if key in sources:
                raise ValueError(f"Duplicate source: {key}")
            sources[key] = cells[1].split("、")
    if required - sources.keys() or baseline - issues.keys():
        raise ValueError(f"Missing: {required - sources.keys()} {baseline - issues.keys()}")
    linked = {key for ids in sources.values() for key in ids}
    if linked != issues.keys():
        raise ValueError(f"Unmapped or unknown issues: {linked ^ issues.keys()}")

    def summary(values):
        counts = Counter(values)
        return " · ".join(f"{v} {counts[v]}" for v in states if counts[v])

    if not text.splitlines()[2].endswith(f" · {len(issues)} 项 · " + summary(issues.values())):
        raise ValueError("Stale total")
    for g in sorted({key[0] for key in issues}):
        group = [v for k, v in issues.items() if k.startswith(g)]
        heading = rf"^## {g} · [^\n]+（{len(group)} 项）\n\n{re.escape(summary(group))}$"
        if not re.search(heading, text, re.MULTILINE):
            raise ValueError(f"Stale group total: {g}")
    return f"{len(sources)} sources, {len(issues)} issues, " + summary(issues.values())


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "ROADMAP.md"
    print(check(path.read_text(encoding="utf-8")))
