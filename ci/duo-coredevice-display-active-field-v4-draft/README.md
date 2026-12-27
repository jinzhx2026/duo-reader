# V4 exact observed CoreDevice display active field (source only)

V3 immutable source freeze8f822bbeee7e05464800a99f469db7e61012f62d /
7f00f9c2bc7192d9fe11e690e56d152ec32c14b1. Actual authenticated V3
run52077498433 activation40f45a0e73de5482d70a53951d4c908f8f7552bd /
10db319f8e44b35c4ab5b14bb2b4d3f77cdb4238: exact bootstatus returned0,
complete Booted inventory/model/runtime and strong actual returned
simulated UUID/details identity, actual details query5.651551s,
display query0.435279s returned0, strict cleanup true. Historical
V3 classifier intentionally red: exact display schema unknown and
details-after not issued. No bracket, mapping, hinge or product proof.

Independently replayed exact historical V1 authenticated run52072965887
and actual V3 with their own original exact receivers: both retain
displays-schema-review-required, strict cleanup true; V3 has strong
details identity and bootstatus authentic zero. No old result changed.

Exact private raw comparison: same v6/699.4 envelope and result keys,
no displayed device identifier in either response. The only added
field is active (boolean) on BOTH returned display rows in V3; LCD
true and LCD-1 false. V1 returned neither active field. No field
removed. All common per-panel values identical except per-created-device
uniqueId UUID values; nativeSize/bounds/physicalSize/scale/type, names,
numeric IDs, primary/backlight/current+native orientation, chrome
and framebuffer mask metadata unchanged. Mask IDs remain valid UUIDs.
No actual private IDs copied into source/fixtures. This is a narrow
observed schema variation, not a device identity or pose change.

V4 verifies exactly either the old full field set on both rows or the
same full set plus boolean active on both rows. Mixed presence,
unknown extra fields, missing required fields or nonboolean active
fail closed. Legacy normalized output is exactly preserved. New schema
variant is observed-v6-699.4-integrated-displays-active-field and actual
active booleans are carried in normalized observations; never infer
them from primary/backlight, never equate active with a hinge angle,
never replace the non-self-identifying display result with guessed
device identity. All prior exact envelope, geometry/proportions,
unique actual IDs, type/scale/primary and raw SHA checks retained.
No device-specific ID hardcoded.

Exact V3 derived native/receiver text changes only distinct diagnostic
kind/name; evaluator transform is separately pinned to exact V2
source segment. No altered/new command, timeout, boot readiness
gate, runtime provisioning, details-before/after returned identity,
one display query, timing, strict created UUID cleanup or private
receiver claim. V3 timeout-only read-only boot observation remains
explicit bootstatusSucceeded=false when applicable. Full bracket
still requires actual same owned simulated details on BOTH sides of
the single display result. No app/build/Metal/hinge/native IO
enumerate/capture/physical fallback. No mapping/capability/product
promotion.

Historical raw independently passed the new exact evaluator:
V1 legacy output unchanged, V3 actual active-field result accepted
as raw non-self-identifying schema only. Historical V3 lacks actual
after-details; no retrospective bracket attribution or synthetic
final row. New actual separate run required. Prior V3 first two
query durations do not yet establish total bracket or ACK55 feasibility.

Distinct kind duo-coredevice-display-active-field-v4, fresh owned name
DuoCoreDeviceDisplayActiveField. Offline:
  python3 -I -B diagnostic.py check --repo REPO --ref EXACT_HEAD
  python3 -B test_active.py REPO
Future authorized native entry:
  python3 -I -B diagnostic.py run --repo REPO --ref ACTUAL --out PRIVATE/citation-proof
After exact official artifact ZIP/cipher hash and age authentication:
  python3 -I -B diagnostic.py classify --repo REPO --ref ACTUAL --authenticated-proof PRIVATE --run RUN --commit ACTUAL

Synthetic tests prove exact derived native inverse transform, unchanged
details evaluator, legacy output equality and active boolean retained
independently of primary/backlight, reject mixed/extra/nonboolean/geometry/
duplicate-ID/self-identification, both complete synthetic bracket routes
and timeout boot route, actual after-details mismatch and cleanup
demotion, exact private authenticated replay with tampering and old
receiver rejection. No actual native, workflow activation, push or
private key access.
