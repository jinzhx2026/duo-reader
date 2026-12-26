# Dormant listening intent / route safety candidate (C01–C03/C05)

Exact base `57f582902fd2cf013a4f8a1d56a5b3ccb7a03a2b`, tree
`bd26193efb586cfc35d11da4c88f099e76539ed4`. Isolated checkout only; this
patch is not applied to formal product or activated. Recheck/rebase against
actual future product base, never apply blindly. No model/song/speech assets
fetched, generated, rendered or played. No native or cloud test invoked.

## Grounded findings and patch

- C02: current zero media level starts a KVO wait and checks only shared
  playing/observation state. A queued callback can outlive its old wait after
  explicit cancel and a fresh play. New `LampVolumeIntent` uses unique ticket,
  current positive finite volume and active playback intent; consumes exactly
  once. `releaseMedia` cancels before invalidating. Category playback/spokenAudio,
  no media volume setter, no audio while initial zero-volume wait, existing
  sentence and offset semantics remain. Not a claim about muting *after* a
  sentence has started; no new continuous volume monitoring is introduced.
- C02/C03: current lamp-close calls close directly (old guarded exit
  candidate 380839a did not enter this product); pending cross-page
  `transfer.resume` survives stop in current code (historical C03 070d86e
  documented same logical interleave). `LampPageTransfer.cancelResume` keeps
  target direction but revokes auto-replay before late parent page delivery.
  `stopForExit` runs synchronously on close, route disconnect/interruption
  began, background/disappear, settings, parallel/edition changes; also
  blocks later onAppear auto-arm. During transfer, pending Play/Pause reflects
  actual authorization and allows explicit cancel, not a submission on stale
  page. Automatic start/cross-page only when active, no resume on interrupt end.
- ImportListening: old separate imported-file sheet has background/disappear
  stop but no route/interruption handlers. Pending load may finish after a
  stop and re-arm autoplay; `ImportStartIntent` preserves only explicitly
  authorized load, consumes once only on active visibility, cancels on
  route disconnect/interruption began/background/sheet disappear/close and
  explicit Play. Late worker may still return parsed book but cannot start
  sound after cancel. Explicit later Play remains available. Importer itself
  unchanged, no new network/model behavior.
- StudioPlayer: old `stop(reset:false)` saves playhead only while isPlaying;
  if stopped by audio interruption before callback, valid paused currentTime
  not saved. Preserve finite existing clip position even when paused (not
  synthesize a new time); reset still zero, completion still reset. Actual
  callback order/AVAudioPlayer behavior must be checked on iOS.
- ParallelReading: adds old-device-unavailable pause for both direct local
  clip and system comparison; interruption pauses only on began, not ended.
  No auto-resume. This does not unify its separate PassagePlayer session or
  zero-volume policy, a remaining C01/C02 question. LampSettings preview's
  own lifecycle and audition handoff require the existing separate C06 work.
- C05: display selected **reading path** (not proof sound played): local page
  recording vs local sentence recording vs system speech, including explicit
  fallback when a recording preference cannot be used for this text. Actual
  selected system voice label and existing unavailable notices remain. For
  file imports, existing system-only route is preserved, marked fallback
  if user selected a bundled recording. `LocalNarrator.swift` unchanged:
  already requires complete separately installed local assets, no implicit
  model download. Its live/benchmark use is not evidence of product runtime
  use or whole-book acoustic consistency. No new audio generation/runtime.

## Offline test and remaining evidence

From any complete clone holding exact base above:

    python3 -B ci/audio-session-intent-draft/test_candidate.py /exact/local/repo -v

This materializes only exact pinned original sources in temporary directory,
checks/applies patch, asserts scope/unchanged LocalNarrator and integrated
Swift call sites. Six actual static source/wiring tests passed on Linux;
seventh test (portable Swift reducer executable) **skipped** because this
host lacks Swift compiler/container tool. `IntentCheck.swift` has explicit
assertions for stale volume ticket/new play/cancel, zero/NaN, one consume,
normal direction/canceled transfer, late import load/no rearm, exact valid
resume and reset. On a Swift-enabled environment, same test command compiles
new actual reducer with IntentCheck.swift and runs it (no AVFoundation,
Speech or network); then independent iOS build is mandatory. No Swift
runtime/device claim yet. Patch whitespace/static scope checks passed.

Physical acceptance still required on 27.3 Duo/iPhone17: four combinations
silent ringer/zero media level, initial full first phrase at user's current
volume, pause/stop while zero and stale callback after explicit replay,
headphone unplug/BT removal, actual call/interrupt plus return, page transition
with delayed parent callback and close/background/settings, post-interrupt
recording resume position and no unintended external-speaker playback,
actual long chapter/source switching, unavailable local recording and
system voice selection, no downloads offline. Capture real original/independent
sound evidence only where authorized; no hardware/quality claims based on
static tests. Listening-intent fix is independent of Files/Atlas/cloud tasks.
