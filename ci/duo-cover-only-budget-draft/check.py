"""Offline source-bound feasibility only. No device, process, workflow or actual admission."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from types import MappingProxyType

FREEZE = "acfe80a5f0a0169dded2212fb5ec7d8cbd9b358a"
TREE = "e28da17b70e610843f66b40a27c4e2f6de3c5ae3"
# Correct exact tree is checked against Git, never inferred from a prefix.
PINS = {
    "ci/duo-current-image-same-host-boot-draft/reconnaissance.py": "c26b2ed73017d2ed7375072eda29cd65a48d947d3bb46dba574f955fa1fa3141",
    "ci/duo-current-image-same-host-boot-draft/readiness.py": "fecdaac185488f6f48977443529e842ed917baf099ee813933e166dd610bcb01",
    "ci/duo-current-image-same-host-boot-draft/cleanup.py": "1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f",
    "ci/duo-current-image-same-host-boot-draft/provision.py": "34d37f0a5eec4165a33c1fc120ddf8de46bb9b964b0028f3a1a68e990db2ea4e",
    "ci/duo-current-image-same-host-boot-draft/owned_boot.py": "c07fbff55bf90ccee4d3eea8375a954c938636370c8c28375596d98dcd48a8c2",
    "ci/record_shelf76.py": "ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c",
    ".github/workflows/duo-current-image-same-host-owned-boot-d09-v2.yml": "9dcb1d41cff7b285f4e5d2224c3315181095661fc340ded4f2e9de97d6978d3a",
    ".github/workflows/duo-d04-synthetic-purge-durability-diagnostic.yml": "c1cbd4086d25765b37868f2a2a7faa60eab92a3a5c42ed7f2827fcf9bd881a8b",
    "ci/duo-cover-only-lifecycle-plan/README.md": "bf9b859aa144aa670ec788df832d59b60930b47fb9fd27046245e22f672866f0",
    "ci/a03-decoder-preflight-draft/preflight.py": "72f7bdad499a59a96c95babebfa70552351215a5ff6896a98980713dc67bd0fb",
}
# Seconds, source-authored ceilings, not elapsed measurements. None = no demonstrated finite
# bound for the complete stage (including owned child termination), not zero/free.
STAGES = MappingProxyType({
    "prepare-source-build-decoder": None,
    "environment-missing-only": 4*27+542+27,
    "before-create-inventory": 45+2,
    "create": 45+2,
    "boot-and-identity": (45+2)+(90+2)+(180+2)+(45+2)+2*(45+2),
    "capture-and-test-reap": None,
    "ownership": 60,
    "cleanup": 300,
    "original-decode-replay": None,
    "seal": None,
    "transfer-and-finalize": None,
})
# Old recorder contains three independently initiated 650s waits: initial wait,
# loop's repeated start wait, clip end wait. Readiness, stop and test waits only;
# NOT a total or a certifiable upper bound (other calls and unbounded kill).
OLD_CAPTURE_WAIT_SUBTOTAL = 3*650+32+40+100+75+15+2*0.8
BLOCKERS = {
    "prepare-source-build-decoder": "No exact cover-only builder/decoder command and direct-child postop/reap cap.",
    "capture-and-test-reap": "record_shelf76.py:101 unbounded proc.wait() after kill; :352 XCTest timed wait can expire after terminate without bounded kill/reap; :326/:328/:80 independent 650s polls; old shell timeout and passive post-hinge LCD/ACK path not unified with absolute deadline; unbounded raw log/event reads and child launch not accounted.",
    "original-decode-replay": "No exact one-stem compiled native decoder and bounded original-size/sample/replay/reap envelope.",
    "seal": "No exact new case envelope allowlist, source/case binding, original size and bounded pack/encrypt/reap.",
    "transfer-and-finalize": "120m D04 precedent 3+1+1 minute steps are not cover-only transfer/cleanup proof; actual own envelope absent.",
}
GATES = {
    "pre-prepare": "prepare-source-build-decoder",
    "pre-create": "create",
    "pre-capture": "capture-and-test-reap",
    "pre-cleanup": "ownership",
    "pre-transfer": "transfer-and-finalize",
}

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def git(repo, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repo), *args],
                                   stderr=subprocess.DEVNULL, timeout=20)

def verify_sources(repo):
    need(git(repo, "rev-parse", FREEZE+"^{tree}").decode().strip() == TREE, "freeze tree drift")
    for path, sha in PINS.items():
        data = git(repo, "show", FREEZE+":"+path)
        need(hashlib.sha256(data).hexdigest() == sha, "exact frozen source drift: "+path)
        # Do not approve from historical source while a newer checkout has different inputs.
        current = Path(repo)/path
        need(current.is_file() and current.resolve()==(Path(repo).resolve()/path)
             and hashlib.sha256(current.read_bytes()).hexdigest()==sha, "checkout source drift: "+path)

def seconds(value):
    need(type(value) is int and value >= 0, "invalid integer seconds")
    return value

def suffix_budget(bounds, gate, *, start, deadline, now):
    """Pure arithmetic on an explicit immutable synthetic contract.
    No public runtime input or permission to run, even when arithmetic fits.
    Same origin and same absolute deadline at every checkpoint.
    """
    need(type(bounds) is dict and tuple(bounds)==tuple(STAGES), "exact stage order/inventory")
    for b in bounds.values():
        if b is not None:
            need(seconds(b)>0, "zero duration")
    for name, value in STAGES.items():
        if value is not None:
            need(bounds[name]==value, "known reserve cannot change")
    need(gate in GATES, "unknown checkpoint")
    start, deadline, now = map(seconds, (start, deadline, now))
    need(start<=now<=deadline and 0<deadline-start<=7200, "clock/envelope not valid")
    tail = list(bounds.items())[list(bounds).index(GATES[gate]):]
    known = sum(b for _,b in tail if b is not None)
    unknown = [n for n,b in tail if b is None]
    remaining = deadline-now
    return dict(remaining=remaining, knownReserved=known, missing=unknown,
                fits=(not unknown and remaining>=known), shortfall=max(0, known-remaining))

def trace_budget(bounds, *, start, deadline, stamps):
    """Exact ordered checkpoint observations under one origin/deadline.
    Synthetic feasibility only; a blocked reserve never suppresses safety cleanup.
    """
    need(type(stamps) is dict and tuple(stamps)==tuple(GATES), "missing/reordered checkpoint")
    times = [seconds(t) for t in stamps.values()]
    need(times==sorted(times) and times[0]==start, "clock regression or reset")
    rows = {g:suffix_budget(bounds,g,start=start,deadline=deadline,now=t)
            for g,t in stamps.items()}
    # A hypothetical completed stage is not a proven elapsed bound if its
    # specification was missing, or elapsed exceeded the declared limit.
    names = list(bounds)
    gates = [names.index(GATES[g]) for g in stamps]
    for a,z,ta,tz in zip(gates,gates[1:],times,times[1:]):
        completed = [bounds[n] for n in names[a:z]]
        need(None not in completed and tz-ta<=sum(completed),
             "missed or unproved completed phase bound")
    return rows

def cleanup_only(*, deadline, now):
    # No incomplete capture or transfer budget can consume the protected 360s.
    # False does NOT permit skipping cleanup: it detects a missed reserve.
    deadline, now = map(seconds,(deadline,now))
    need(now<=deadline, "expired cleanup deadline")
    return deadline-now>=STAGES["ownership"]+STAGES["cleanup"]

def audit(repo):
    verify_sources(repo)
    known = sum(b for b in STAGES.values() if b is not None)
    return dict(scope="source-only-feasibility-not-native-admission",
                freeze=FREEZE, declaredReadinessActiveMax=sum(STAGES[k] for k in
                    ("environment-missing-only","before-create-inventory","create","boot-and-identity")),
                oldReadinessActiveCap=1320, oldReadinessHeadroom=87,
                oldRecorderWaitSubtotal=OLD_CAPTURE_WAIT_SUBTOTAL, knownFullReserve=known,
                actual120m="unproven-blocked", blockers=BLOCKERS,
                gates={g:suffix_budget(dict(STAGES),g,start=0,deadline=7200,now=0) for g in GATES})

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo", type=Path)
    print(json.dumps(audit(p.parse_args().repo), sort_keys=True))
