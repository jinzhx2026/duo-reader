# Post-authentication Duo posture/mapping diagnostic replay

Source-only receiver for distinct native pose preflight source
8023200435b7e842f48b01474d9af52dc5585b5c/tree
7b3bf24b59898af80bcd48d7abbba7cc9781b6d1. Never a D09 product pass.
No capture or CoreDevice request, native activation or push.

Only after the existing authorized private receiver authenticates the precise
run/activation/ZIP/cipher identity, use its private extracted directory:

    python3 -I -B ci/duo-pose-mapping-diagnostic-draft/diagnostic.py \
      --authenticated-proof "$PRIVATE" --run "$RUN_ID" --commit "$ACTIVATION" --repo "$PWD"

This tool does not decrypt or authenticate ciphertext itself. It independently
checks the exact fail-only D09 manifest, three allowed raw members/bytes and
digests, and source freeze/pins. For a positive *diagnostic observation only*,
replay all exactly ordered raw command rows, same fresh simulator canonical
UUID inventory/create/boot/runtime/model/app absence, exact build/invocation/
summary/tree and strict first-cleanup report. Validate native two settled
angle+AX frame samples before and after the host exact same-UUID enumeration
for each 0/pi/0 posture, ordered request/query/ACK/post and actual summary
brackets. Recompute port mapping from raw actual command output and require
exact recorded copies, reject duplicate/colliding active LCDs and mismatching
claims. Unrelated freeform Xcode stdout is not evidence. Missing/duplicate/
negative/altered actual records cannot produce a positive observation.

Output is a narrow JSON diagnostic classification with numeric simctl
ports per pose, closed both panel visibility, stable IDs and whether the
paired mapping prerequisite was observed. It is not recorder readiness or
paired original evidence, physical hinge, same reader TXT case, product
or optical acceptance. Actual stage0 recorder-help missing flags is unchanged.
Partial/blocked source report cannot promote; a claimed positive with missing/
incorrect evidence or unconfirmed strict cleanup raises an error.

Offline synthetic-only checks:
    python3 -B ci/duo-pose-mapping-diagnostic-draft/test_diagnostic.py "$PWD" -q

Covers exact manifest rehash and actual-source parser, complete three pose
shape, wrong UUID/commands, duplicate/missing raw records, wrong post-ACK
timing, wrong AX frame/angle, unconfirmed cleanup, wrong result identity,
wrong case, inconsistent claims and blocked report negative. No private
data, actual device or native execution was accessed by the author.
