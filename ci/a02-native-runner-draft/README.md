# A02 first-paper hint native lifecycle (dormant)

This runner is limited to the one actual ordinary-phone XCTest
`DuoReaderUITests/A02FirstHintUITests/testPhoneFirstHintNoWarmOrColdRecurrence`
from exact source freeze 60809a1d722c8ac40fde4351e8fe1af5db111162
(tree 4567d0affdafec0701dbf2c38fd0c3587386112a). No workflow is installed,
no native device has run these revised files, and no formal product is edited.

The source transform adds only six real recorder request/ACK boundaries and
the generated test folder/case marker. An independent formal source manifest
binds PaperTools diagnostic observer and new test (two paths), generated
plists, exact arm64 native build artifacts/test plan and compiler filelists.
No flag is added to expose the hidden hint, no preference is seeded/cleared
and no existing recording is modified.

One fresh iPhone 17 simulator with exact Xcode 27.3/27C47, iOS 27.3, model
iPhone18,3 and one native portrait LCD 1206x2622 produces three exact, untouched
simctl HEVC recordings:
- 01-first-paper: starts before first book tap and spans untouched first
  paper, visible hint lifecycle, real footer reveal and return to hall.
- 02-warm-paper: starts before warm book tap and spans untouched paper,
  explicit already-introduced lifecycle, real footer and hall return.
- 03-cold-paper: starts after actual app termination and before real app
  relaunch, then spans normal hall/reopen and untouched cold paper.
  The test process remains alive across the actual target termination.
Every capture waits for recorder readiness before release; every end is
blocked until the host observes the app container, reads packet-independent
passive log bytes and stops the original recorder.

Five exact read-only checkpoints: initial fresh absent passive log + one
actual live process; first and warm append-only bytes + same actual PID;
stopped no reader PID + same container and unchanged/preserved append-only
history; cold appended log + one different live PID. Host /bin/ps process
command must match the actual native device data root and reader executable,
not a test marker. The same native simctl get_app_container must be observed
throughout. Passive source replay must match external host PIDs, exact first
hint appearance/completion timing and explicit warm/cold suppression.
Silence alone cannot pass. All snapshots and process observations remain
inside the private receipt.

The strict existing original gate independently binds all three exact
codec/LCD originals, raw encoded sample counts, strictly monotonic PTS,
AVFoundation native full-frame decoded rows, hashes, event chronology, test
summary and actual device identity. A separate conservative span guard bounds
first PTS and continuous three original durations against actual released
UI windows and recorder stop, using the same two-second tolerance as the
D05/B08 gates. It does not claim exact optical alignment, repair samples,
or accept a shortened clip. Exact fresh UUID boot, cleanup and unchanged
source/binary bindings are mandatory. One decoder precompiles before the
sole simulator creation; no retry/codec fallback is embedded.

**A transport/native lifecycle PASS does not prove optical acceptance.**
The manifest explicitly retains `actualOpticalAcceptance: "pending"`.
A separate authorized human/private optical review of the actual three
unaltered continuous recordings must verify the user-visible first hint
appears and disappears, and no hint recurs across both full warm and cold
untouched paper intervals. Hidden AX, passive state, repeated captures, and
sparse XCTest screenshots cannot substitute. No physical-device/display
claim. No actual result exists yet.

Private receipt: existing strict v3 age recipient, distinct version
A02-UI-1 / mode first-hint-phone, exact dedicated 19-member allowlist (three
MP4s, native/source/build metadata, five observation-related files and logs);
failure-only partial allowlisted receipt is retained as failure. Only a
single encrypted object.age can leave the native job. Raw diagnostic logs,
JSONL, screenshots, xcresult and originals must not be published. Receiver
fully replays authenticated ciphertext/run-bound archive and all gates; not a historical
admission or a new optical verdict. No private identity is used in local tests.

Local tests are synthetic metadata/ledger/transport, source prep and reverse
checks on isolated exact Git clones, not actual UI:
`python3 -B ci/a02-native-runner-draft/test_runner.py "$(pwd)"`.
