# V3 Duo CoreDevice read-only post-bootstatus-timeout observation (dormant)

Exact V2 source freeze4cea0e6ed3ce29c52da06344fbae888441726473 /
2dbe68af2276e328825a814b0ad7fe7e90799ad3. Actual V2 run52075806185,
activation7f3817c42770bb1f9fc11239ca2be95998a29584 /
73680320d3e31ffdd5db29729e0ce09711cc35d0, authenticated private D09 fail
independently replayed. Runtime missing then official exact install ready,
fresh create and exact boot returned rc0. The single exact bootstatus
owned UUID -b command timed out180s with owned child exit confirmed.
No afterboot inventory, model/runtime query, details, display, after-details,
or query timing issued; strict cleanup true. This is not bootstatus
success, booted-state evidence, a device capability, or a mapping result.

Historical V1 actual run52072965887 had exact boot and bootstatus rc0;
complete afterboot inventory45s timed out with owned child exit then its
existing 120s retry returned rc0, exact owned Booted name/type/runtime/data
path, model/runtime getenv rc0, actual details returned explicit exact
owned UUID and hardware UDID plus simulated/booted/model/iOS27.3/24C64/
provider. Actual displays raw schema observed but response lacks a device
identifier. This supports an independent fresh Booted+returned identity
check for read-only CoreDevice inquiry, NOT replacement proof of bootstatus,
SpringBoard/app readiness or visual motion.

V3 is a narrowly distinct read-only diagnostic and exact immutable V2
derived-source transform. Keep the one exact bootstatus180s call and
record its actual outcome. Only the already reviewed strict bounded
collector's explicit timeout-owned-child-exited status admits the
existing complete afterboot inventory route. No extra bootstatus query,
no timeout extension, no new retry or alternative command. The existing
afterboot inventory gate remains exactly45s / at most one120s retry only
on its own confirmed owned-child timeout, as independently exercised in
V1; exact same freshly created UUID, Booted/name/type/data path/runtime,
then exact model/runtime getenv and strong actual returned details identity
and simulated/booted provider/model/runtime properties. Only after all
these independent observations can readOnlyBootReadiness describe the
read-only owned Booted identity. It expressly states post-timeout route
and bootstatusSucceeded=false on timeout path. Actual returned nonzero or
unknown bootstatus stops, as do missing/not-Booted inventory, model/runtime
mismatch, unknown details or returned identity/properties mismatch.
Neither successful boot command nor timeout itself constitutes readiness.

After that gate the whole V2 bracket is unchanged: single actual display
query with strict actual v6/699.4 schema, then exact same owned details-after,
same raw private file provenance and actual passive query timings, no
display self-identification claim. Never promote bracket to mapping,
hinge, full/product/capability, optical or physical device result.
Strict exact created UUID cleanup remains; cleanup-unconfirmed demotes
the read-only readiness and attribution classification. No bootstatus
success manufactured from observed Booted or provider detail.

No Metal/build/app/hinge/capture/native IO enum/physical fallback.
No new native command beyond those already in V2 completed path, only
the exact V2 path is conditionally allowed to continue after the specific
observed bootstatus timeout. No broad retry or waiting behavior change.
Source-only, no native/activation/push/paid. Distinct kind
duo-coredevice-display-boot-observation-v3, dedicated fresh name
DuoCoreDeviceDisplayBootObserved.

Offline:
  python3 -I -B diagnostic.py check --repo REPO --ref EXACT_HEAD
  python3 -B test_boot.py REPO
Future separate authorized native entry:
  python3 -I -B diagnostic.py run --repo REPO --ref ACTUAL --out PRIVATE/citation-proof
After exact official artifact ZIP/cipher hash and age authentication:
  python3 -I -B diagnostic.py classify --repo REPO --ref ACTUAL --authenticated-proof PRIVATE --run RUN --commit ACTUAL

Source tests use exact prior V2 synthetic schema/driver fixture with only
the bootstatus outcome / postboot return differences. They cover exact
V2 native+receiver source scope, zero path unchanged, timeout-only
independent readiness gate with/without already-existing inventory retry,
nonzero/unknown timeout outcome, non-Booted/missing exact UID, wrong
model/runtime/weak returned details, malformed replay args/timeouts or
fake bootstatus success/readiness, strict cleanup demotion. No actual
native result or user files are produced/modified by these tests.
