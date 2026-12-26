"""Offline state-side contract ONLY; never accepts native proof or modifies a container."""
import hashlib
import json
import plistlib
from pathlib import Path
import runpy

TXT = "落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
STAGES = ("before_atlas", "epub_focus", "child_focus", "restored_focus",
          "epub_reader", "txt_focus", "txt_reader")
TARGET = (1, 8)
BASE = (0, 0)

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def unique(pairs):
    out = {}
    for k, v in pairs:
        require(k not in out, "duplicate JSON key")
        out[k] = v
    return out

def load(raw):
    return json.loads(raw, object_pairs_hook=unique)

def inputs(repo):
    fixture = runpy.run_path(str(Path(repo) / "ci/epub-d09/build_fixture.py"))
    return ((TXT, "OrbitHarbor", ".txt", tuple(TXT.decode().splitlines())),
            (fixture["build"](), fixture["TITLE"], ".epub", fixture["PARAGRAPHS"]))

def check_snapshot(repo, catalog_raw, prefs_raw, originals, anchors):
    """Validate independently read catalog, prefs and BOTH originals at one checkpoint.
    originals maps exact digest filename to bytes; not a product API or seed.
    """
    specs = inputs(repo)
    catalog = load(catalog_raw)
    prefs = plistlib.loads(prefs_raw)
    rows = catalog["volumes"]
    require(type(rows) is list and len(rows) == 2 and catalog.get("removed") in (None, []), "two fresh local volumes")
    expected_names = set()
    for i, (raw, title, ext, paras) in enumerate(specs):
        digest = hashlib.sha256(raw).hexdigest()
        key, rev, filename = "owned." + digest, "import-1:" + digest, digest + ext
        expected_names.add(filename)
        matches = [r for r in rows if r.get("id") == digest or r.get("title") == title]
        require(len(matches) == 1 and all(matches[0].get(k) == v for k, v in
            dict(id=digest, title=title, file=filename, source=None).items()), "catalog identity " + title)
        require(originals.get(filename) == raw, "original bytes " + title)
        position = prefs[key + ".paragraph"]
        require(type(position) is int and position == anchors[i], "actual persisted anchor " + title)
        encoded = prefs[key]
        require(type(encoded) is bytes, "record Data")
        record = load(encoded)
        require(type(record["page"]) is int and record["page"] == position and record["paragraphCount"] == len(paras), "record position/count")
        require(type(record.get("visited")) is list and bool(record["visited"]), "actual visit required")
        matches = [e for e in record.get("extracts", []) if e.get("index") == TARGET[i]]
        require(len(matches) == 1, "unique target extraction")
        extract = matches[0]
        require(type(extract["index"]) is int and extract.get("capturedRevision") == rev
                and extract.get("dwellRevision") == rev and extract.get("text") == paras[TARGET[i]], "actual exact dwell source " + title)
    require(set(originals) == expected_names, "unrelated or missing original")
    # Read-only snapshots compare exact serialized record bytes; don't conflate equal anchors with unchanged records.
    return tuple(prefs["owned." + hashlib.sha256(s[0]).hexdigest()] for s in specs)

def check_sequence(repo, snapshots):
    require(tuple(snapshots) == STAGES, "checkpoint order")
    anchored = (BASE, BASE, BASE, BASE, (0, 8), (0, 8), TARGET)
    records = [check_snapshot(repo, *snapshots[s], anchors) for s, anchors in zip(STAGES, anchored)]
    require(all(row == records[0] for row in records[:4]), "tree navigation wrote reading records")
    require(records[4][0] == records[3][0], "EPUB return changed TXT record")
    require(records[5] == records[4], "TXT focus wrote reading records")
    require(records[6][1] == records[5][1], "TXT return changed EPUB record")
