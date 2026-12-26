# Paired actual Duo 27.3 imported TXT transition (inactive host draft)

Against exact integrated product + closed-cover harness + transition test at
faa576d4cabbb383374537def9d80f13fcb839b8. No workflow trigger here. Run only in a
fresh disposable checkout on verified Xcode 27.3 Build 27C47 with exact
iPhone Duo (iPhone19,4) iOS 27.3 runtime, checked native XCUIHinge support, and
the appropriate XcodeGen. This draft is not a native pass.

## Execution

    bash ci/duo-transition-d09/run.sh

The driver first performs the exact closed proof source preparation and then
the isolated import-transition mutation. It builds a single exact UI test plan,
uses the historical XCTest attachment retention settings (keepAlways, screenRecording)
before test execution, and targets only the fresh device and
DuoReaderUITests/FilesRootTests/testDuoTXTTransition. Device creation/boot and
cleanup remain the hardened closed driver. It retains the real system Files
export and import, unique matched catalog bytes, two exact original paragraphs,
native hinge state 0 → π → 0 and working reading controls in the same reader.

The two original outer HEVC clips use simctl LCD. Only after the closed hinge
marker and two real import clips does it require distinct verified LCD and LCD-1
mapping, and record 03-transition-inner on LCD-1. If LCD-1 is absent while
closed, block the transition rather than open unrecorded. One simctl recorder
ever runs at a time. The XCTest cover capture spans the entire case; the same
fresh result bundle must produce exactly one original MP4 attachment for the
exact case and device, retaining capture timestamp and byte digest. No second
simctl recorder, screenshot splice, resizing, transcode, composite or substitute
cover is accepted. The host copies only the exported original bytes. The final
pair mapping must remain identical to the pre-transition pair.

## Evidence gate

- Toolchain, boot UUID/model/runtime, exact one passed XCResult test, correct
  attachment case/device, original screen sizes (1398×2034 outer; 2007×2853
  inner), actual native closed/import assertions, same TXT callback/catalog.
- Exactly seven endpoint evidence files and two request files; native angles,
  API source, expected viewport, original text and tools checked in temporal order.
- Three simctl original stop/digest records with ordered handshakes and per-clip
  mapping; one original XCTest attachment with independently checked size/hash.
- AVFoundation decodes every original sample, enforcing exact dimensions,
  monotonic PTS, complete track timeline and measured max gap. It does not
  delete black/repeated frames or edit either original.
- Strict temporal coverage: cover attachment timestamp must be consistent with
  capture start before the first recorded export and its actual decoded span
  must cover native requests through the last stable captured endpoint; the
  conservative earliest inner recorder launch + decoded span must also cover
  that interval. Require at least two genuine decoded samples in each active
  stable-panel interval (using conservative request-to-ready ambiguity for
  inner). A completion timestamp, ambiguous/missing attachment, wrong
  display, truncated original, or insufficient time span is rejected.
- This is capture metadata temporal coverage, not frame-level synchronization.
  Historical XCTest timestamp is not independently an optical clock; before
  visual acceptance independently inspect both original recordings in
  presentation order. If exact temporal registration is needed, add the
  historical visible optical clock to the disposable imported-reader probe
  and independently calibrate both files (do not retime either original).
  No claim of visual seamlessness, smoothness, continuously measured hinge,
  physical hardware, half-fold, upside-down or audio output.

## Receipt and fail cases

Run from the private disposable directory. The only supported new transfer is
the same existing age pipeline with separate exact member allowlist:

    python3 -I -B ci/duo-transition-d09/transition_host.py seal "$result" "$run" "$commit" |
      age --encrypt --recipient "$RECIPIENT" -o private.age

Use exact corresponding verifier kind `duo-transition` with
ci/receipt/verify.py. Existing D09 and A/B kinds are unchanged. Do not publish
raw files or XCResult. The final ciphertext is necessary but not sufficient:
verify hashes/manifest/identity independently and review authentic original
media before test acceptance. On failure retain diagnostic ciphertext using
result=fail; never report the presence of an attachment or a passing compile
as native transition verification.

## Prepared offline

Exact pinned archive source mutation succeeded; Bash syntax and Python host
tests passed. No Mac dispatch, Xcode build, simulator run, AVFoundation compile,
or actual paired movie evidence was generated while preparing this draft.

The first two outer originals also report the closed-cover metadata coverage
review. Impossible origin/overspan fail; uncertain short VFR span emits
reviewRequired and must be resolved by examining the original. Temporal
metadata plausibility is not optical synchronization.

The same closed-cover identity gate accepts only the observed generic Xcode model label with exact native boot, named device/OS build/arch, invocation, time and dual mapped LCD corroboration. Each original also must match its untouched MP4 encoded sample table/count/raw composition timestamps to every AVFoundation-decoded row. No native paired attachment metadata has been observed in this new route; its existing exact attachment identity requirement is unchanged.
