# E02 gross original span adjunct (dormant E02-CANVAS-2)

The old complete unmocked E02 `host.binding` and original MP4 sample parser
accepted 80-second actual-structure synthetic UI arms (100→180, 300→380) with
only 0.5-second original metadata-only MP4 PTS (3 HEVC samples; exact size,
digest, native synthetic case/device/source/note/cleanup/arm identity). This is
a concrete admission gap, not actual failed native E02 video. Preserve frozen
E02 generated source adapter `92a5cc2257dfb3f961ef26aa3b45509b243d1e57`,
all original source/UI/record/sample/cleanup and generated source gates.

Save exactly `span.py`, `test_span.py` and this README under
`ci/e02-generated-span-draft/`. The runner derives the existing V2 original
run/seal scripts with exactly one adapter path replacement, reversible to V2
and then frozen originals. Native `gate` executes original strict sample gate
unchanged, then strict gross span; failure is still native failure even if
original sample completeness marker exists. Positive sender/receiver replays
original full V2 binding including generated/compiler/source/record/cleanup
and exact original sample tables, then computes gross original span again and
requires exactly one canonical new marker after original sample marker. No
new raw member, retiming, transcode, synthetic recorder or native evidence.
Failure receipt remains native=null; no relabel of old E02-CANVAS-1 or any
future older uncorrected V2 output. Same never-activated V2 receipt identity
and case, strictly strengthened native binding `originalGrossSpan`.

Actual original complete decoder PTS rows already independently bound to
encoded tables by existing gate. Require first PTS -0.01..1s, positive
last−first span, at least max(finish−ready, finish−release)−2s, no more than
stop−request+2s on each exact original clip. E02 case prints saved/reflow/cold/
reopen checkpoints without epoch timestamps; actual end signal follows final
required state assertion and carries actual host runner epoch. Do not invent
per-marker timestamps or infer dense visual coverage from metadata. Keep
ordered UI checkpoints/arm start/end in old binding. Report span, ready/release
to actual finish, total recorder window, sample count and max PTS gap for
private review only; no optical inference or relaxed strict original sample
verification.

Offline exact synthetic suite:

    python3 -I -B ci/e02-generated-span-draft/test_span.py . "$PARENT" -q

Full unmocked original binding accepts previous 80s/0.5s metadata-only bypass;
new coverage rejects, accepts 79s PTS aligned with actual synthetic UI windows,
rejects either short arm, upper duration mismatch and outside origin bounds.
Sender/receiver wrapper requires exact canonical marker (prior generated build
binding mocked only in this specific synthetic wrapper structural test; full
original binding already executed separately with actual original parser).
An additional full synthetic TAR sender/receiver regression exercises both old generated-build and original sample/record binding, and new gross-span marker, without mocks: older uncorrected V2 admits short metadata; corrected V2 rejects on sender and replay, plausible span with exact marker passes.
No native, key, raw real media, CI dispatch or public upload. Outer must use
this adjunct's shell derivation/receiver CLI, pin exact source freeze, and
include these four tests in addition to all old E02 and generated scope tests.
