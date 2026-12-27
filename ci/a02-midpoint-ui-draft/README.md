# A02 actual mid-first-hint termination and seen-only cold suppression (dormant source)

Official exact revised A02 same36 source freeze
37f6f1cc5aa9b64b36d424a9ac968fb81e977ea4 /
b129a27b6e386da3472de7ca1e7ee1a78b8724b1. Exact revised product map
cd3c8fb3484e096e80addd13103289b5bbcc73d54b1e420d736c4d55f809d5f7.
PaperTools verified product postimage eda15c4f… unchanged except the
isolated simulator-only passive observer diagnostic patch (new diagnostic
postimage 4a6a67c47ad84d75a57d464448f6abdc88a4d98a25bad9f316b619c494131c36);
one new actual XCTest. Exact combined37 diagnostic map
01850105601c6eb6ab49f45fad0b51fdd12bfb6c1b6872d8553d9912cc69f3fc
(35 App / 2 XCTest changed paths). Reverse diagnostics yields exact revised
A02 product and original 35 other source paths byte-for-byte.

Distinct test
DuoReaderUITests/A02MidpointHintUITests/testPhoneHintMidpointTerminateAndColdSeenSuppression.
Existing old formal A02 candidate/test full first hint completion, warm and
cold suppression NOT reused or relabeled; this case specifically tests
the previously missing mid-first-hint stop before automatic completion
with legacy introduced still false. No native workflow, Mac/Swift, UI,
actual preference read or raw original has run here.

## Actual intended source/UI behavior

- Fresh ordinary iPhone app starts normal hall and actual 雾港来信 sample
  (no test data/default seed/reset, no direct-reader shortcut). Existing
  shelf/hinge diagnostic flags plus simulator-only -a02MidpointAudit logs
  actual mount/task/first hint onAppear (after original seen assignment),
  explicit initial/delayed suppression, hide/completion/unmount, actual
  ProcessInfo PID, current source anchor value, AppStorage & UserDefaults
  Boolean reads and epoch. Does not change existing assignment timing,
  visible hint/AX condition, normal control gesture, task wait, reading
  progress or UI. No observer action, waiting or injected state; log file
  lives only in actual app temporary container.
- First clip starts before book tap. Host initial checkpoint reads actual
  app container and fresh absence/false of old/new preference flags.
  XCTest arms host midpoint before normal actual book tap; it never
  sleeps assuming the hint was displayed and never double taps controls
  before termination. Host must observe actual exact hint-mounted event
  with hint=true, seen=true, introduced=false, exact first-page status,
  same live first app PID and *actual raw app preference plist*
  seen=true/legacy introduced=false. Two consecutive stable raw reads;
  no ACK from in-process state alone. Strict ≤1.8s mount→observation/ACK,
  exact real request, mounted/observation/ACK epochs, PID and raw log/
  plist hashes. Host writes only a private runner synchronization file.
- XCTest reads actual ACK and immediately calls normal app.terminate(),
  command start ≤2.55s from actual mount, then waits actual notRunning.
  No normal shelf return or other tool interaction before this. If
  actual timer completes, storage not observed in time, or host/AX delay
  misses the midpoint, fail closed. No forced hard kill, fake time or
  changed duration. If normal teardown's legacy onDisappear writes
  introduced=true, this is **non-discriminating**, not a positive
  result: stopped raw prefs must still show seen=true/legacy=false and
  host process inventory none. Normal termination is not a guarantee
  of hard-kill disk flush.
- Second clip starts before normal fresh launch. Actual same app data
  container, independent distinct cold live PID and same sample/paper.
  Actual visible paper/anchor and hidden controls stable for full 4.7s,
  with independently replayed exact stable interval, explicit real
  seen=true/introduced=false task suppression marker and raw preferences
  still equal before any new gesture. Any repeated actual hint or first
  normal completion anywhere rejects.
- After host cold pre-gesture checkpoint, actual normal 0.7s long press
  on paper opens real controls, no note editor; normal 收起控件 action
  returns to same paper/focus, then full 4.7s stable window again.
  New actual task suppression has old introduced=true AND seen=true,
  distinct from previous discriminating cold check. Final actual raw
  preference state and same cold PID must agree.
- Native lifecycle and passive onAppear event do not prove optical
  visibility. Actual strict original HEVC samples/decode/elapsed span/
  same UUID cleanup and separate optical review required. No fixed/
  continuous/imported cross-mode, physical phone/Duo, active concurrent
  callbacks or arbitrary hard-kill guarantee.

## Future exact native runner integration (not executed)

Two untouched clip stems `01-first-midpoint`, `02-cold-suppression`
use existing phone-layout-UUID Documents start/end/ACK contract. Exact
host adapter `host_observation.py` only reads actual same simulator
data root from live simctl inventory; future host must pass that exact
fresh UUID and actual XCTest alive callback. While first original
recording remains active:
1. Before releasing first start recording ACK, call capture(initial)
   on first start file. Keep exact raw event/pref snapshots privately.
2. Before waiting first clip end, wait actual midpoint request file
   `01-first-midpoint.midpoint`, call watch_midpoint with initial
   verified row and real test process alive predicate. It waits for
   actual mount and raw seen flag, writes the distinct structured ACK
   itself atomically; do not replace with generic empty recorder ACK.
3. On first end signal after actual terminate/notRunning, capture(stopped)
   before recorder end ACK; same app container, none PID, exact raw
   preference gate.
4. Start cold original before second release; intercept actual
   `02-cold-suppression.cold-suppressed` file and capture(cold) before
   ordinary empty ACK allowing subsequent actual long press. Verify raw
   discriminating state first. On final clip end capture(final).
5. Preserve five raw snapshots + exact hashed timing/PID rows and actual
   XCT log. Independent replay requires append-only exact observer
   prefixes, actual raw plist Boolean keys, actual request/ACK binding,
   exact first/termination/relaunch/cold/stable/gesture markers and distinct
   process inventory. Never infer suppression merely from absent log.
   Verify exact actual XCTest, original media and all native source/
   binary/device/cleanup gates separately before a distinct encrypted
   receipt; old A02 receipts cannot be reused/restamped.

If raw app state is not persisted or termination too late for the short
bounded window, preserve actual failure; do not tune the duration or
write defaults. No raw public output. This source-only package does not
install or execute a native host.

Offline regressions:

    python3 -B ci/a02-midpoint-ui-draft/test_midpoint.py "$PWD" -q

Independent exact ordered source37 preparation/verify with actual frozen
source, drift rejection, synthetic raw log/real plist replay and
synthetic clock/host ACK counterexamples only (no actual Swift/UI/OS).
