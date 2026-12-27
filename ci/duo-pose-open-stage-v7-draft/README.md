# V7 Duo opened-marker stage observation (dormant source only)

Authenticated V6 actual run52063429338 activation
25ec8d5717f8573acca4791c749522868e675c84 /
cf4fa68caf81965606e60bc4613da1ed24ac643d: exact runtime, Metal and full
build succeeded; actual closed-before mapping command returned rc0 in
27.975s, request to ACK39.751s; both native hinge stable pairs zero with
466x678 AX, actual LCD panel ID1 and LCD-1 ID3. Then the global native
marker deadline elapsed, BUILD INTERRUPTED, no opened marker/query/full
XCTest outcome, strict cleanup true. This is a genuine partial closed
observation, not a full pose pass or evidence of why the opened marker
was missing.

Exact V6 fixture is uninstrumented between the closed end marker and
opened start marker: read current hinge, set pi, immediate readback and
strict assertion, then two consecutive valid foreground AX frame/angle
samples and atomic start marker write. The synchronous setter, getter,
AX calls, stable loop, marker IO and elapsed global case budget therefore
cannot be distinguished from V6 terminal error alone.

V7 observes only this previous gap: after closed completion, passive
atomic numbered records before/after real hinge getter/setter/readback,
stable entry, each real pre-stable frame/angle/foreground read and
accepted/rejected sample, stable return/timeout, and opened start
publication. No extra hinge/AX/device call or synthetic sample. A journal
write error or 2048-record cap disables only observation, not the actual
original assertions or path. The unchanged stable loop30s, ACK55s,
owned read-only enum cap40s, and global host300s remain unchanged. No retry,
delay extension, pose substitution, source product change, recording or
additional native command.

On actual opened marker wait failure only, the host snapshots the same
known test directory before cleanup using bounded read-only regular
records (2048 x1024 bytes, explicit filename order and digest; any actual
opened start marker <=8192 bytes is separately retained). Actual host
wall epochs, original elapsed monotonic budget, wait exception and
explicit post-wait process poll time separate the failed wait from later
capture. Observation lives only in the existing private checks.json and
run.log final diagnostic. Raw events can occur before wait begins or after
wait ends; independent replay distinguishes last observed stage by wait
end vs latest capture. Stage gaps, invalid paths/records, missed write or
cap are not causal proof. Even a last entered API call does not prove the
API was blocked; actual returned values establish only those observations.

Distinct kind duo-native-pose-mapping-open-stage-v7. All previous V6
runtime, Metal, owned query, unchanged exact hinge/AX samples, raw panel
mapping, full exact XCTest summary/tree and cleanup gates remain. No
positive promotion from stage records, partial rows, failed capture, or
this source-only work. The separate receiver can replay V6 partial closed
prefix and V7 raw stage observation after exact authenticated transport.
verify_observation(o,previousClosedRow) is platform-independent and
returns only observed stage/sample counts, optional start marker presence
and cause='not-established'.

Offline checks (no Mac):
    python3 -I -B ci/duo-pose-open-stage-v7-draft/run.py check
    python3 -B ci/duo-pose-open-stage-v7-draft/test_stage.py "$PWD"

Synthetic tests cover exact V6 source inverse transform, unchanged
actual access/clock/pose sequence, all transition prefixes, stage written
after wait end, actual sample predicate and two consecutive accepted
rows, wrong readback, exact stable deadline, wrong marker, malformed
raw/digest/gap/duplicate, premature timeout, bad poll clock, and bounded
read-only capture with no missing marker fabrication. No native Swift
compile, simulator run, optics, workflow activation, product merge or push.
