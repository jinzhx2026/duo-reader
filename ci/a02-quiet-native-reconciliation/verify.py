#!/usr/bin/env python3
"""A02 quiet/midpoint one-path overlay and canonical identity check only."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

PIN = "0ce7a152aefb7c9ebbeb4419d5a830e1bfd5d7be"
P = "DuoReader/PaperTools.swift"
U = "DuoReaderUITests/A02MidpointHintUITests.swift"
A03 = "ci/a03-minimal-formal-integration-draft/a03-minimal-five-path.patch"
A02 = "ci/a02-first-hint-persistence-draft/a02-first-hint-after36.patch"
MID = "ci/a02-midpoint-ui-draft/midpoint-observer.patch"
FIRST = "ci/a02-first-hint-draft/first-hint-observer.patch"
UI = "ci/a02-midpoint-ui-draft/A02MidpointHintUITests.swift"
MANIFEST = "ci/combined36-d04-consumer-draft/manifest.json"
QUIET_VERIFY = "ci/a02-paper-hint-quiet-draft/verify.py"
BLOBS = {
    P: "8d920d00e8ccca1df23e57a51331de2dfbea9375",
    A03: "25bed80a5aababce0d01e3580b5adb8b88732667",
    A02: "87aabced62f403b64d2403a4dda55f956953180a",
    MID: "de09794908fabb4affa0f160f3be51831d5ebe12",
    FIRST: "c8d31c7de3e10583d469f2810a1112d243ce6b60",
    UI: "9bbc672a54c2984d8cd543f515149cf7c6dcd1cd",
    MANIFEST: "dac924687e10e17bef7b66212d9c115060a79d65",
    QUIET_VERIFY: "20187c78b9b642f2c71d17fbd15c25a338a377e1",
}
FORMAL = "79737c3d5dfd7ddfd2a55df60b03a623c92065846308f0e914cb571fd66e258b"
GEOMETRY = "c41520a086601fdf4e093d54c8b34255c8a84765ac4bb23a0135482bd3d5f9ed"
PRODUCT = "eda15c4ff424950f7c1de4e32a7ba389d2ca416d7fafac31af51864be0be18a0"
QUIET = "641180c11e0f02a98aa9971a50ac0821d4050947f679bd1790316bc99d25b60a"
OBS = "4a6a67c47ad84d75a57d464448f6abdc88a4d98a25bad9f316b619c494131c36"
BOTH = "021ff136b21e7efd2026d8fce041058ae7fd8f5ef168331b2a3b8efbdc2dbd98"
OLD_FIRST = "6424d0e91fba0f6b0b2f5f010e498c1dc7de8ea9f81e15a54e71389f6624789e"
UI_SHA = "96e2c2f3af84fd80b4b7f66b3151d1bab97a0a539b8502061fc7df2abc5b843f"
OLD = b'    @Environment(\\.accessibilityReduceMotion) private var reduced\n'
NEW = (b'    @Environment(\\.accessibilityReduceMotion) private var deviceReduced\n'
       b'    @AppStorage("desk.quiet") private var quietDesk = false\n'
       b'    private var reduced: Bool { deviceReduced || quietDesk }\n')
MAP_PRIOR = "72cabae89b953a923a65e2849b21592571e7a33000ea5901a139a84560092c54"
MAP_PURGE = "29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
MAP_PRODUCT = "cd3c8fb3484e096e80addd13103289b5bbcc73d54b1e420d736c4d55f809d5f7"
MAP_OBS = "01850105601c6eb6ab49f45fad0b51fdd12bfb6c1b6872d8553d9912cc69f3fc"
MAP_QUIET = "b1b2c8d61f94c8a27515fb13b70a53ccfd1902ddf868b423d1a07c8e9dc070df"
MAP_BOTH = "e786d5c1e7466d1593327da0abf09510eb822ca53546837159811dffc3144719"


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned(repo, head, name):
    def git(*args):
        return subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(repo), *args], timeout=45
        )
    raw = git("show", PIN + ":" + name)
    blob = BLOBS[name]
    expected = b"100644 blob " + blob.encode() + b"\t" + name.encode() + b"\n"
    need(git("ls-tree", PIN, "--", name) == expected
         == git("ls-tree", head, "--", name), "tracked mode/blob " + name)
    need(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == blob
         and git("show", head + ":" + name) == raw, "tracked bytes " + name)
    return raw


class AnchorError(ValueError):
    pass


def swap(raw, old, new, label):
    if not old or raw.count(old) != 1:
        raise AnchorError(label)
    return raw.replace(old, new, 1)


def hunks(raw):
    if raw.startswith(b"diff --git "):
        prefix = b"diff --git a/" + P.encode() + b" b/" + P.encode() + b"\n"
        choices = [x for x in re.split(rb"(?m)(?=^diff --git )", raw) if x.startswith(prefix)]
        need(len(choices) == 1, "exact target diff")
        lines = choices[0].splitlines(keepends=True)
        lead = 1
        if lines[lead].startswith(b"index "):
            lead += 1
    else:
        lines = raw.splitlines(keepends=True)
        lead = 0
    need(lines[lead:lead + 2] == [b"--- a/" + P.encode() + b"\n",
                                    b"+++ b/" + P.encode() + b"\n"], "exact target header")
    i = lead + 2
    out = []
    while i < len(lines):
        header = lines[i]
        m = re.fullmatch(rb"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n", header)
        need(m is not None, "hunk header")
        counts = tuple(int(m.group(k) or b"1") for k in (2, 4))
        i += 1
        a, b = [], []
        while i < len(lines) and not lines[i].startswith(b"@@ "):
            line = lines[i]
            need(line[:1] in (b" ", b"+", b"-") and line.endswith(b"\n"), "hunk row")
            if line[:1] != b"+":
                a.append(line[1:])
            if line[:1] != b"-":
                b.append(line[1:])
            i += 1
        need((len(a), len(b)) == counts, "hunk counts")
        out.append((header.decode().rstrip("\n"), b"".join(a), b"".join(b)))
    need(bool(out), "nonempty hunks")
    return out


def apply(raw, patch, reverse=False):
    hs = hunks(patch)
    for header, a, b in reversed(hs) if reverse else hs:
        raw = swap(raw, b if reverse else a, a if reverse else b, header)
    return raw


def expected_reject(raw, patch, header):
    try:
        apply(raw, patch)
    except AnchorError as exc:
        need(str(exc) == header, "unexpected rejection hunk")
    else:
        raise ValueError("incorrect overlay accepted")


def unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate manifest key")
        result[key] = value
    return result


def mapsha(rows, count):
    need(type(rows) is dict and len(rows) == count
         and all(type(k) is str and type(v) is str
                 and re.fullmatch("[0-9a-f]{64}", v) for k, v in rows.items()), "map shape")
    return sha(json.dumps(rows, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def verify(repo):
    head = subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(repo), "rev-parse", "HEAD"], timeout=45
    ).decode().strip()
    need(re.fullmatch("[0-9a-f]{40}", head), "exact current HEAD")
    subprocess.run(["git", "--no-replace-objects", "-C", str(repo),
                    "merge-base", "--is-ancestor", PIN, head], check=True, timeout=45)
    raw = {name: pinned(repo, head, name) for name in BLOBS}
    formal = raw[P]
    geometry = apply(formal, raw[A03])
    product = apply(geometry, raw[A02])
    need([sha(x) for x in (formal, geometry, product)] == [FORMAL, GEOMETRY, PRODUCT],
         "exact source reconstruction")
    need(apply(product, raw[A02], True) == geometry
         and apply(geometry, raw[A03], True) == formal, "legacy layer inverses")
    quiet = swap(product, OLD, NEW, "quiet anchor")
    observed = apply(product, raw[MID])
    both = apply(quiet, raw[MID])
    need([sha(x) for x in (quiet, observed, both)] == [QUIET, OBS, BOTH],
         "exact ordered source hashes")
    need(swap(observed, OLD, NEW, "quiet after observer") == both, "both layer orders")
    need(apply(both, raw[MID], True) == quiet
         and swap(both, NEW, OLD, "reverse quiet after observer") == observed
         and swap(quiet, NEW, OLD, "reverse quiet") == product
         and apply(observed, raw[MID], True) == product, "both exact inverse orders")
    first = apply(formal, raw[FIRST])
    need(sha(first) == OLD_FIRST and apply(first, raw[FIRST], True) == formal,
         "legacy observer only on formal")
    expected_reject(product, raw[FIRST], "@@ -66,6 +66,9 @@")
    expected_reject(quiet, raw[FIRST], "@@ -66,6 +66,9 @@")
    expected_reject(first, raw[MID], "@@ -91,21 +91,79 @@")
    expected_reject(observed, raw[MID], "@@ -91,21 +91,79 @@")
    prior = json.loads(raw[MANIFEST], object_pairs_hook=unique)["final"]
    need(mapsha(prior, 36) == MAP_PRIOR and prior[P] == GEOMETRY, "prior identity")
    purge = {**prior, "DuoReader/LibraryView.swift":
             "dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc"}
    revised = {**purge, P: PRODUCT}
    need(U not in revised and sha(raw[UI]) == UI_SHA, "unchanged midpoint UI identity")
    diagnostic = {**revised, P: OBS, U: UI_SHA}
    qmap = {**revised, P: QUIET}
    qdiag = {**diagnostic, P: BOTH}
    need([mapsha(x, n) for x, n in ((purge, 36), (revised, 36), (diagnostic, 37),
                                    (qmap, 36), (qdiag, 37))]
         == [MAP_PURGE, MAP_PRODUCT, MAP_OBS, MAP_QUIET, MAP_BOTH], "canonical identities")
    need(set(k for k in revised if revised[k] != qmap[k]) == {P}
         and set(k for k in diagnostic if diagnostic[k] != qdiag[k]) == {P},
         "one changed map entry")
    print("A02 QUIET/MIDPOINT PAPERTOOLS ONLY: both orders and inverses; four rejected hunks")
    print("quiet36 identity", MAP_QUIET)
    print("quiet-midpoint37 identity", MAP_BOTH)
    print("NO FULL PRODUCT RECONSTRUCTION, SWIFT, APP, OR NATIVE RESULT")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    args = parser.parse_args()
    verify(args.repo.resolve())
