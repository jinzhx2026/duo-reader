#!/usr/bin/env python3
"""Stage only the two inert, verified F04 Foundation source buffers."""
import argparse
import hashlib
import json
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREPARER = "a925b6e567a6e79bf18a952ea9f5e70ddcb41d02"
OUTPUTS = {
    "F04DecisionSemanticInputs.swift": "06c4ae4c407b56e3380249283c9268923bb19027",
    "F04DecisionSemanticChecks.swift": "e5680a6ad0f5f85c6af086a818c1ea3c8fe2a8b5",
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def physical_directory(path):
    chosen = path.absolute()
    need(chosen.is_dir() and chosen.resolve() == chosen and not chosen.is_symlink(),
         "not a physical directory: " + str(chosen))
    return chosen


def destination(root, group, requested):
    out = requested.absolute()
    need(out.resolve() == out and out.parent.is_dir() and out.parent.resolve() == out.parent,
         "require physical existing output parent")
    need(not out.exists() and not out.is_symlink(), "output must not exist")
    for forbidden in (root, group, HERE):
        need(out != forbidden and not out.is_relative_to(forbidden)
             and not forbidden.is_relative_to(out), "require fresh disjoint output")
    return out


def stage(root, group, requested):
    root = physical_directory(root)
    group = physical_directory(group)
    out = destination(root, group, requested)
    preparer = HERE / "prepare_inputs.py"
    need(preparer.is_file() and not preparer.is_symlink() and preparer.resolve() == preparer
         and preparer.stat().st_nlink == 1 and blob(preparer.read_bytes()) == PREPARER,
         "exact original source-only preparer")
    # Evaluate only the exact previously reviewed source preparation module;
    # run_name is not __main__, so its CLI is not invoked.
    module = runpy.run_path(str(preparer), run_name="f04_pinned_source_preparation")
    buffers = module["prepare"](root, group, HERE)
    need(type(buffers) is dict and set(buffers) == set(OUTPUTS), "exact source inventory")
    encoded = {name: text.encode("utf-8", "strict") for name, text in buffers.items()}
    need({name: blob(data) for name, data in encoded.items()} == OUTPUTS, "exact output hashes")
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    for name, data in encoded.items():
        path = out / name
        with path.open("xb") as handle:
            handle.write(data)
        path.chmod(0o400)
        need(blob(path.read_bytes()) == OUTPUTS[name], "read-back hash")
    need({path.name for path in out.iterdir()} == set(OUTPUTS), "staged source inventory")
    return {"scope": "F04_TWO_SYNTHETIC_SWIFT_SOURCES_ONLY", "files": OUTPUTS,
            "compiled": False, "executed": False, "decisionsReadOrWritten": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("group_package", type=Path)
    parser.add_argument("fresh_external_output", type=Path)
    args = parser.parse_args()
    print(json.dumps(stage(args.root, args.group_package, args.fresh_external_output), sort_keys=True))
