#!/usr/bin/env python3
import pathlib, hashlib, json, sys
base = pathlib.Path(sys.argv[1])
pins = json.loads(pathlib.Path(__file__).with_name("source-pins.json").read_text())
actual = {}
for path, expected in pins["pins"].items():
    raw = (base / path).read_bytes()
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == expected, path
    actual[pathlib.Path(path).stem] = raw.decode("utf-8")
for name, stem, term, count in pins.get("anchors", []):
    assert actual[stem].count(term) == count, name
print(f"{len(pins['pins'])} exact context pins; {len(pins.get('anchors', []))} source anchors. No Swift/runtime claim.")
