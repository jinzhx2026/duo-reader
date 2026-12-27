# A02 first mounted hint persistence · independent source-only successor

ROADMAP A02 requires first-use discovery and no repeat after reopen. Old
ordinary-phone A02 candidate already measures full first hint completion,
warm reopen and cold reopen on formal PaperTools; it does not cover an
interrupted first hint before the auto-hide completes, or actual other
mode/gesture conflict. Historical gestures for #320/#328/#330 are not
this evidence.

Concrete source-level gap in exact actual combined36 PaperTools: existing
`reader.marginHint.v1` (introduced) is written on ordinary footer press,
long press, after the 2900ms hint interval or onDisappear while showing.
It is **not** written at actual hint view mount. If the application exits
abruptly after showing the hint but before timer completion and without
onDisappear, there is no required persistent state assignment and a new
reader may display the same hint again. Also the existing 380ms delayed
task checks introduced only before the delay, not immediately before
requesting the overlay. No actual hard-kill or visual recurrence is
claimed from source inspection.

Narrow reversible PaperTools-only successor after actual strict
combined36 native compile run 52008882181 (78e94919ff2500b96f36e271248faf99b0763621/
6d0a2ebc1246d6cae466db487b587b5fe17bb7c0). Exact previous complete same36
map 29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f;
PaperTools pre c41520a086601fdf4e093d54c8b34255c8a84765ac4bb23a0135482bd3d5f9ed
→ post eda15c4ff424950f7c1de4e32a7ba389d2ca416d7fafac31af51864be0be18a0;
new same36 map cd3c8fb3484e096e80addd13103289b5bbcc73d54b1e420d736c4d55f809d5f7.
All other 35 changed source paths exact unchanged, including fixed,
continuous and imported callers and actual geometry from A03.

Keep the legacy shared introduced key, all existing trigger/dismissal
writes, exact footer geometry, 0.42s/5pt simultaneous long press,
hidden/non-hit-testable hint, fade durations and 380/2900ms timing
unchanged. Add a distinct shared UserDefaults-backed
`reader.marginHintSeen.v1` flag, written at actual hint view onAppear.
The two flags OR-suppress future first hint task admission; check both
before and after the initial 380ms wait, reject cancellation. Do not set
the legacy introduced flag early, because the existing visible condition
`hint && !introduced` would hide the current hint immediately. The new seen
flag does not participate in this visible condition, so the current hint
continues its normal 2900ms display and legacy dismissal mutation.
Existing introduced=true users remain suppressed without migration;
a user who departs before the actual mount and has not pressed still
qualifies for a future first opportunity. No user defaults reset,
synchronize/forced write, OS settings mutation, new gestures, reading
progress, source annotation changes, or hidden AX exposing. This is an
earlier persistent preference assignment, **not** a guarantee of durable
disk flush after power loss/SIGKILL, or optical frame visibility merely
because onAppear fired.

Offline exact source tests:

    python3 -B ci/a02-first-hint-persistence-draft/test_source.py "$PWD" "$PARENT" -q

Exact ordered source reconstruction, one-path apply/reverse, complete
same36 byte/mode validation, three previous actual mode caller postimages,
wrong source/fixture/extra path rejection, exact old/new source event
order projection and pure actual policy extraction. Source-only and no
actual Swift available here. Optional one new pure Swift host fixture
on genuine Mac, separate from historical fifteen:

    python3 -I -B ci/combined36-purge-filelist-draft/run.py prepare --ref "$ACTIVATION"
    python3 -I -B ci/a02-first-hint-persistence-draft/prepare.py prepare --ref "$ACTIVATION"
    python3 -I -B ci/a02-first-hint-persistence-draft/prepare.py verify --ref "$ACTIVATION"
    python3 -I -B ci/a02-first-hint-persistence-draft/prepare.py extract --ref "$ACTIVATION" --out "$FRESH_PRIVATE"
    swiftc "$FRESH_PRIVATE/PaperHintAdmission.swift" "$FRESH_PRIVATE/PaperHintChecks.swift" -o "$FRESH_PRIVATE/check"
    "$FRESH_PRIVATE/check"

Fixture exhausts four Boolean policies and checks a dedicated random
UserDefaults suite through new preference instances, not actual app
defaults or durable hard-kill process behavior. Actual strict 35 App /
1 XCTest source compilation should use this exact successor independently;
old A02 observer source is formal PaperTools and its old native workflow
is NOT evidence of or directly applicable to this changed 36.

Future independent actual native acceptance: fresh ordinary phone actual
first paper, actual passive hint mount and observed real persisted seen
key while still visible before auto-hide, then terminate the target and
verify notRunning; normal cold reopen same source with explicit introduced
OR seen skip and no hint through full original window. Include first
uninterrupted normal hide and legacy introduced=true suppression as
separate bounded cases if not already covered by old A02. Actual source
onAppear marker alone cannot certify optical visibility. Strict original
recorder sample/span/UUID and independent optical review needed. No
native, physical device, cross-mode, concurrent callback, actual hard-kill
or product integration claim. No workflow activation/push.
