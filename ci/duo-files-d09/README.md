# Actual Duo 27.3 closed-cover Files regression (inactive draft)

Use a fresh exact integrated product (the six accepted paths, not the
unaccepted EPUB or return-console patches). A real iPhone Duo simulator
device type, iPhone19,4, iOS 27.3 runtime, Xcode 27.3 build 27C47 and simulator
SDK 27.3 are mandatory. The test uses the original TXT actual export and
system Files selection, unique catalog, the two exact paragraphs and listen
entry, and adds explicit native XCUIHinge angle=0 endpoint and 466×678pt outer
reader frame assertions. The initial hinge observation is before export;
angle=0 is checked again at the end. These are endpoint observations, not a
continuous-angle trace. HAS_XCUI_HINGE is required; no injected angle.
The original HEVC outer recordings use the exact mapped 1398×2034 LCD.
A second display may be mapped while closed, but is not recorded here.
Never claim the inner display, half-fold, unfolded, return crossing, upside
down, audio or physical hinge from this closed-cover test.

The run.sh driver uses a disposable checkout; it adds the existing passive Files
markers and modifies only the test/recorder/decoder there, not product.
The boot gate uses one bounded read-only listing timeout retry, identity
and empty-app checks are unchanged. One local boot record carries its
verified identity to the recorder, avoiding the repeated hard-25s list query.
The recorder waits for the fresh test runner's native closed marker and first
export start before querying the outer LCD; each clip has its own mapping and
the final mapping is checked. The raw mapping strings and their timestamps
are kept in the existing displays.txt receipt member as a JSON object.
Only the recorder synchronization budget is extended from 55s to 90s to fit
the bounded mapping read before recorder readiness; UI action timeouts and
assertions are not changed. Validation binds toolchain, actual XCResult
device UUID/model/OS, the mapped LCD, capture and XCTest times, normal stop
and byte size, original digests and every monotonic PTS sample/count, actual
hinge and viewport marks, selection, bytes and catalog. Independently verify the
ciphertext and original media before acceptance, retain failures.

10 Linux tests (device/runtime/model/mapping, synthetic receipt positive and
negative cases, and marker-before-mapping order), exact integrated archive
prepare including original pinned test and capture adapter, Python/Bash
syntax passed. No Swift compilation or native test in preparing this draft.
Do not trigger alongside any active Mac. Dispatch a separate exact pinned
workflow only after existing queued case resolves. Follow with an actual
native half/open/return case recording both independent screens, not a
synthetic layout or screenshot substitution.

## Separate transition draft (not executable as a paired proof yet)

transition_prepare.py and transition_validate.py are isolated second-stage
drafts after the exact hardened closed preparation. The test retains the
actual imported TXT and requests native 0°→180°→0°, checking the same
original paragraphs, native hinge/source, logical outer/inner geometry,
and working reading controls. The validator checks the endpoint/request
evidence and capture window independently. Host paired-recording
orchestration (native XCTest cover recording plus simctl inner, distinct
mapped IDs before transition, original timing/digests, both full decodes)
still must be wired and validated. No Swift compile or native evidence
exists for this draft; do not dispatch it as a complete test or infer
physical hinge, half-fold, upside-down or smoothness.

Independent metadata review also checks plausible original PTS origin and
rejects decoded span longer than recorder lifetime plus tolerance. A
conservative short-span review flag is not itself an optical verdict: a
reviewRequired flag requires independent original timeline/visual inspection
before anyone treats that clip as complete evidence. No fixed FPS or small
maximum gap is assumed.

## Narrow XCResult identity correction and encoded-sample completeness

Actual closed-cover run 51913475462 passed the exact XCTest (1/1), native
hinge/466×678 reader, real system TXT import/callback/catalog/bytes and
returned strict AVFoundation PTS output. The Xcode 27.3 XCResult device
reported **modelName=iPhone**, not iPhone Duo. It reported deviceName
DuoClosedFiles (the exact created simulator name), architecture arm64,
iOS 27.3 build 24C64, and the same UUID as the verified native boot record
(type iPhone-Duo, model iPhone19,4, Booted). The receipt showed distinct
outer 1398×2034 LCD and inner 2007×2853 LCD-1 mapping in all three
actual enumeration snapshots. The generic label is not accepted alone:
actual case/destination/27.3-arm64 build-plan invocation, strict summary
time window, existing native hinge/viewport marks and all other checks
are required. For the exact generic label require ≥2 separate matching
paired maps including the final map. This is hardware-identity
corroboration only; the closed test still does not record/prove inner UI.
No other generic/model label, ordinary phone, wrong name/build/arch,
wrong UUID or missing paired corroboration is accepted.

The historical receipt **remains FAIL**. Crucially, independent original
MP4 inspection found 397 declared/encoded/decoded/unique PTS on 01-export,
but 2103 declared/encoded samples on 02-import and only 2101 distinct
raw PTS and 2101 actual AVFoundation output rows. Two encoded packets
share each of 8745 and 66849 ticks at timebase 1/600. The native decoder
omitted one sample per duplicate; its strict decoded-only timestamp
sequence therefore did not expose the corrupt original timeline.

The new shared `ci/original_sample_table.py` cross-checks the untouched
original MP4 video stsz/stts/ctts tables and simple unedited video timing,
encoded native dimensions/codec, full sample count, and exact raw
composition timestamps against every reported AVFoundation sample.
Packet decode-order B-frame reordering is expected; duplicate original
composition timestamps are not. No remux, deduplication, replaced
timestamps, synthetic frames or lowering of the strict gate. Unsupported
fragmented or edited sample tables fail closed. Paired host validates
each of its four distinct originals the same way.

Offline tests exercise the generic model correction, rejecting incorrect
identity, missing/colliding/drifting LCDs, wrong exact invocation or time
binding; separate metadata-only sample fixtures reject suppressed duplicate
samples, missing samples, mismatched PTS, dimensions or codecs. The
authenticated original receipt can be replayed **read only** by setting
`DUO_AUTHENTIC_RECEIPT` to its private local directory when running
`python3 -I -B -m unittest discover -s ci/duo-files-d09 -v`. Exact historical
identity is recognized, 01-export encoded sample check passes, and full
strict validation rejects 02-import duplicate raw timestamps. No historical
artifact, manifest, CI state or native result is changed. A fresh whole
native run is required for full original evidence acceptance.
