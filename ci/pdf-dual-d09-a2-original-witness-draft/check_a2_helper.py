"""One stock-derived recorder helper; no App, network, media, or optical claim."""
import ast
import hashlib
import math
import re
import sys
from pathlib import Path

PIN = "32dd4d87a4abf7fb48a0f72ade60837f297dc5c0"
PAIRS = [["    rows = re.findall(r\"^D09 (\" + group + r\") ([^\\r\\n]+)$\", log, re.M)","    rows = re.findall(r\"^D09 (\" + group + r\")(?=[ \\t\\r\\n]|$)([^\\r\\n]*)\\r?$\", log, re.M)"],["    p.require(all(re.fullmatch(r\"[0-9]+(?:\\.[0-9]+)?\", value)","    p.require(all(re.fullmatch(r\" [0-9]+(?:\\.[0-9]+)?\", value)"]]

def check(condition, message):
    if not condition:
        raise SystemExit(message)

def load(path):
    with Path(path).open("rb") as f:
        raw = f.read(65537)
    check(len(raw) <= 65536, "recorder input exceeds cap")
    prefix = ("blob %d" % len(raw)).encode("ascii") + bytes([0])
    check(hashlib.sha1(prefix + raw).hexdigest() == PIN, "wrong recorder input")
    source = raw.decode("utf-8", "strict")
    for a, b in PAIRS:
        check(source.count(a + "\n") == 1, "recording source anchor drift")
        source = source.replace(a + "\n", b + "\n", 1)
    tree = ast.parse(source)
    defs = [n for n in tree.body if isinstance(n, ast.FunctionDef)
            and n.name == "a2_witness_window"]
    check(len(defs) == 1 and not defs[0].decorator_list, "unexpected helper shape")
    class Gate:
        @staticmethod
        def require(ok, message):
            if not ok:
                raise Rejected(message)
    ns = {"p": Gate, "re": re, "math": math}
    exec(compile(ast.Module(body=defs, type_ignores=[]), "<pinned-a2-helper>", "exec"), ns)
    return ns["a2_witness_window"]

class Rejected(Exception):
    pass

def main():
    check(len(sys.argv) == 2, "usage: python3 check.py A2-recorder-afterimage.py")
    parse = load(sys.argv[1])
    n = "dual-a-2-original-mounted"
    good = f"D09 a-scan 10\nD09 {n} 11\nD09 a-page3 12"
    tests = [(good, (11, 12)), (good.replace("\n", "\r\n"), (11, 12)),
             ("D09 a-scan-extra\n" + good, (11, 12))]
    tests += [(f"D09 {n}{x}\n" + good, None) for x in ("", " ", "\t", " 9")]
    tests += [(good.replace(" 12", x), None) for x in (" 11", " 10", " 1e1", " nan", " 0", " " + "9" * 400)]
    for i, (log, expected) in enumerate(tests):
        try:
            got = parse(log)
        except Rejected:
            got = None
        check(got == expected, "unexpected control " + str(i + 1))
    print("A2 RECORDER HELPER 13/13; VISUAL REVIEW PENDING")

if __name__ == "__main__":
    main()
