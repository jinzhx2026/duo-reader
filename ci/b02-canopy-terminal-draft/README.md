# B02 · explicit decoder terminal failure fallback (dormant)

Source-only targeted improvement, not a cold-start speed claim nor an
explanation of old "飞出" / entrance hitability failures. Exact actual
validated combined36 cue-cleared candidate 52008882181, activation
78e94919ff2500b96f36e271248faf99b0763621/tree6d0a2ebc1246d6cae466db487b587b5fe17bb7c0,
source map 29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f.
LibraryThreshold.swift was unchanged actual formal source in that build
and remains unchanged on latest inspected formal branch. New standalone
B02 delta touches only DuoReader/LibraryThreshold.swift:
pre 35cc12bf53e408274ca85ea8effac6373e81863e6a317a6e6f9e377ba0dc962b
post 36c22612419ed867089b042d3ece7b4892f36d850487d67966f5ef4c848057fb
patch cd1e4bd8ff55b8a2785a8ba7e26b86907552484d14afb8b5c7809aa979d92c5d.
Independent prior36 + B02 actual-source map 37 paths
da4efb7f098d76759eea331bfc64f43439801eac5ffdd7959d2d901143b1d524
(canonical sorted JSON); former 36 all unchanged. Do not confuse with
separate E06 new37 scope. Any cumulative future compile binds the
new combined map separately; not a product merge.

## Concrete current source gap

B02 roadmap requires cold/warm/skip/decode-failure entry without white
flash. Current CanopyFilmView listens only for successful end; actual
AVPlayerItem terminal failure status or failure-to-end notification
does not reach its completion. Existing 4.4-second safety timeout and
manual touch still work, so this is not proof of a completely blocked
entrance. It is a direct missing failure path: terminal decoder failure
can only wait on that existing fallback instead of immediately using
the existing static poster path. No actual decoder-error observation,
user tap issue or speed improvement is inferred from this code.

Apple documents the exact two separate terminal failure mechanisms:
- https://developer.apple.com/documentation/avfoundation/avplayeritem/failedtoplaytoendtimenotification
- https://developer.apple.com/documentation/avfoundation/avplayeritem/status-swift.property?language=objc

Observe the exact item's successful end and failed-to-end notifications,
and key-value status initial/new (only .failed, never unknown/buffering).
All callbacks enter the existing main queue and carry a unique token
per start. Consume at most one terminal event for the current start;
old, queued-after-dismantle, duplicate or replaced callbacks cannot
complete a new player. Before player release invalidate the generation,
invalidate KVO, remove both notification observers, pause and release
the original player. Keep the last layer until existing SwiftUI
CanopyRest replaces it (no new nil-frame before callback).
Missing asset uses the existing asynchronous completion semantics
with generation guard. New fixed diagnostic canopy-decoder-failed
is emitted only for accepted actual failure callback; old
canopy-complete still denotes static reveal, not proof successful film
playback. No raw error data, model/network or user data.

The byte-exact remainder of LibraryThreshold (CanopyFilm representable,
all SwiftUI body, 650ms prewarm, 4.4s timeout, 220/250ms exit, disabled
controls, tap/entry/fade and reduce-motion behavior) is unchanged.
No change to successful AVPlayer mute/video gravity/actionAtItemEnd/
playImmediately or scene/material construction. No new layout, hitbox,
button identity, timer or speculative startup prewarm. No direct entry,
no fake scene-ready or controls-ready from a decoder callback.

## Historical actual scope

ROADMAP/HANDOFF records #327 dual-device static20s and book-store clicks
after scene readiness, #331 stale AX entry target with no threshold-tap,
#333 programmatic early entry (not real touch), #334 timing callback
experiment no proven improvement/reverted, #347 iOS27.3 programmatic
entry and store click with real physical cold-touch still unverified.
Actual later D09 real import/cold acceptance is a separate case.
The current "飞出" dynamic label has no stable AX identifier, but source
alone does not establish its old hitability failure or the measured
material delays. Leave them unmodified, don't rerun prior passed routes
or recycle a timing measurement as actual touch responsiveness.

## Verification

    python3 -I -B ci/b02-canopy-terminal-draft/test_candidate.py . -q

Actual 4 local source tests passed, one actual pure Swift host test
skipped due unavailable compiler (5 tests total, 3.887s): exact prior
36→37 prepared source and reversible one-path patch, byte-for-byte
unchanged threshold gestures/timers/representable and normal player
settings; exact successful/terminal failure observer paths, generation
consumption and cleanup ordering; exact gate extraction and fixture
scope. No actual AVFoundation/native playback, Swift compilation, UI
or cold-start performance evidence here.

Future host test extracts actual pure product gate (not fake AV playback):
    python3 -I -B ci/b02-canopy-terminal-draft/extract_gate.py --source <exact-patched-LibraryThreshold.swift> --out <fresh-dir>/CanopyPlaybackGate.swift
    swiftc <fresh-dir>/CanopyPlaybackGate.swift ci/b02-canopy-terminal-draft/CanopyPlaybackGateChecks.swift -o <fresh-dir>/gate-check
    <fresh-dir>/gate-check
The host fixture checks single terminal, duplicate channel, cancellation,
stale/replaced generation and unrelated token. Real AVFoundation
failure callback, missing/unreadable actual bundled fixture, static
poster and actual user tap remain distinct future native acceptance,
not claimed by host gate. No native/push/main changes.
