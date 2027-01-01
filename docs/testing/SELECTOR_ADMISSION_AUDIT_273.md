# DuoReader 27.3 — legacy simulator selector admission audit
2027-01-01 17:00 CST, verification-only independent read-only diagnostic. Base `dce7420fd20f9c7c0d6efb0fbc259b28a702fce2`; no changes to formal product roots, main, existing verification branches or workflows.

## Actual result and scope

Retrieved `ci/select_simulator.py` from the verification branch and executed its exact bytes in Python on the managed Linux computer. Git blob SHA-1 was independently computed as `7e997f7de601441b8aee1e77b9dce0448ee1c7b0`. The test substituted an in-process trap for `simctl`; no real simulator command ran. All metadata below is deliberately synthetic. The declared build and type properties are test inputs, not claims about the exact keys or device type identifiers returned by any particular runtime. Historical actual Duo capability run [51698252672](https://github.com/jinzhx2026/duo-reader/actions/runs/51698252672) separately observed the official 27.3 runtime 24C64, iPhone19,4 boot and capability PASS, without app or recording.

| Case | Strict expected | Observed legacy selection |
|---|---|---|
| Baseline | Accept | Accept |
| Same release, wrong build | Reject | Accept (RED) |
| Same device display name, other device type | Reject | Accept (RED) |
| Unavailable runtime | Reject | Reject |
| Wrong release | Reject | Reject |

Terminal: `SOURCE_BLOB 7e997f7de601441b8aee1e77b9dce0448ee1c7b0 STRICT_AGREEMENT 3 OF 5 SYNTHETIC_LEGACY_ONLY`. Process exit 0 because the diagnostic asserts the observed mismatch, **not** because strict admission passed. This is a source-bound synthetic finding; not a new portable PASS lane and not evidence of an actual incorrect simulator, offered build, or product/runtime failure. Do not override the existing stronger formal admission checks.

## Reproduce against the pinned source (no CI or Mac required)
Run in a checkout that contains the base commit:
```sh
git show dce7420fd20f9c7c0d6efb0fbc259b28a702fce2:ci/select_simulator.py > /tmp/duo-selector-audit-stock.py
python3 - /tmp/duo-selector-audit-stock.py <<'PY'
import hashlib, types, json, sys
from pathlib import Path
src = Path(sys.argv[1]).read_bytes()
blob = hashlib.sha1(f"blob {len(src)}\0".encode() + src).hexdigest()
assert blob == "7e997f7de601441b8aee1e77b9dce0448ee1c7b0", blob
stock = types.ModuleType("stock")
exec(compile(src, "stock_select_simulator.py", "exec"), stock.__dict__)
def no_create(*args):
    raise AssertionError("unexpected simulator call")
stock.simctl = no_create
rid = "com.apple.CoreSimulator.SimRuntime.iOS-27-3"
model = "iPhone Duo"
runtime = dict(identifier=rid, isAvailable=True, version="27.3",
               buildversion="24C64")
device = dict(name=model, isAvailable=True, udid="SYNTHETIC-DEVICE-A",
              deviceTypeIdentifier="com.apple.CoreSimulator.SimDeviceType.iPhone-Duo")
def run_case(title, r, d, expected):
    try:
        got = stock.choose(model, [r], {r["identifier"]:[d]})
        accepted = True
    except (SystemExit, AssertionError) as e:
        got = str(e)
        accepted = False
    print(json.dumps(dict(case=title, accepted=accepted,
          strict_expected=expected, match=accepted==expected, result=got)))
    return accepted == expected
checks = [
    run_case("baseline", runtime, device, True),
    run_case("wrong-build", dict(runtime, buildversion="SYNTHETIC-WRONG-BUILD"), device, False),
    run_case("same-name-other-device-type", runtime,
      dict(device, deviceTypeIdentifier="com.apple.CoreSimulator.SimDeviceType.iPhone-17"), False),
    run_case("unavailable-runtime", dict(runtime,isAvailable=False), device, False),
    run_case("wrong-version", dict(runtime,version="27.2"), device, False)
]
print("SOURCE_BLOB",blob,"STRICT_AGREEMENT",sum(checks),"OF",len(checks),"SYNTHETIC_LEGACY_ONLY")
assert checks == [True,False,False,True,True], checks
PY
```

## Handoff: conditional next action

The legacy `ci/select_xcode.sh` (blob `2f842e01ba8f0e1f5f3f6b11eb5f6bdaefc0de4c`) also overwrites DEVELOPER_DIR with the fixed /Applications path. A legitimate vendor-provided protected alternative must be wired explicitly into an isolated runner only after independent same-host ancestry/ACL/signature checks, exact Xcode 27.3 build 27C47, SDK 27.3, actual runtime build 24C64 and genuine Duo identity. Do not use the legacy selector alone as a formal qualification gate. Obtain real device/runtime metadata from the admitted host, bind all later invocations to that verified developer path, disallow fallbacks, and confirm actual boot with independent device identity and recording evidence. Do not change permissions or move vendor toolchains, weaken admission, or infer proof from synthetic fixtures. No eligible new host signal yet; no cloud Mac allocated and no fees. The original-speed optical/audio and independent cold-install/root/PID requirements remain HOLD.
