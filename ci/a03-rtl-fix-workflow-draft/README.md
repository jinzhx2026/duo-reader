# A03 actual phone RTL logical-offset correction (dormant)

This is a new phone-only candidate, not a native result. The historical actual
activation `3d093c8e209da4e3058379ac5f5c7ed16027f483` / run 51987691904
completed LTR and failed the first RTL collapsed controls frame, x328 rather
than x>=366. The three exact source-only corrections are frozen at
`d68114cb1a26fbdeba28fbeccd47204cc9435784` (tree
`d208c80a902949fd868b1b7de282040f3aa16a0c`). No old receipt is relabelled.

Save these five files only at `ci/a03-rtl-fix-workflow-draft/`, then choose
an exact current public development parent containing the complete candidate
and this folder. No product source or existing workflow edits are needed.

    python3 -I -B ci/a03-rtl-fix-workflow-draft/generate.py --repo . --parent "$PARENT" > /tmp/a03-rtl-fix.yml
    python3 -I -B ci/a03-rtl-fix-workflow-draft/test_generate.py . "$PARENT" -q

The sole activation path is
`.github/workflows/duo-a03-geometry-phone-rtl-logical-offset.yml`, commit
message exactly `Verify actual A03 unscaled RTL phone logical offset correction [duo-a03-phone-rtl-logical-offset]`.
After creating the one-path commit, verify exact ordinary direct parent,
message, single add mode 100644, bytes before any push:

    python3 -I -B ci/a03-rtl-fix-workflow-draft/generate.py --repo . --parent "$PARENT" --verify-head "$ACTIVATION"

Exact previous actual workflow templates/pins, depth256 bounded ancestry,
first attempt, public repository, one free shared group, Xcode27.3/iOS27.3,
identical decoder/toolchain/HEVC recording, strict cleanup and original sample
gate, existing age release hash/public recipient and one ciphertext transfer
are preserved. Native run wrapper derives exact disposable shell postimage
`df07ffa2ba7fe0bc1931b50d5fce22acb37d8cf7304aac8e52daa0bf3ca49e5f`.
Immediately after proven original `capture.prepare`, it checks exact three
preimages, applies only the frozen patch, checks complete tracked formal
scope for exactly three changed paths and validates all three postimages and
unchanged generated XCTest SHA
`7348890820a1c117a8c2a39a6497f941e0c4b4a2b0d2482b1129c452c082ddde`.
Before simulator creation/decoder compile it logs a private exact binding of
actual git commit, patch SHA, all three product postimages and test hash.
After both honest arms, original decoder sequence verification and strict
cleanup, it rechecks source and binding order before the unchanged original
sample gate. No new test hook, no altered geometry or AX expectations, no
sensor/Files proof. Fail results may retain genuine partial private evidence;
no successful binding claim without actual full positive result.

Receipt remains A03-GEO-1 because format/case/experiment, exact original
XCTest source and actual geometry proof are unchanged; the distinct actual
activation commit and artifact name identify corrected product. On receiving
and independently authenticating/validating a successful existing receipt,
add the following mandatory corrected-product identity check using its
actual activation commit and extracted **authenticated** original run.log:

    python3 -I -B ci/a03-rtl-fix-workflow-draft/runner.py check-authenticated-log --log "$AUTHENTICATED_RUN_LOG" --commit "$ACTIVATION"

This supplements, never replaces, the strict historical receipt verifier. It
requires exact unique commit/postimage/test binding before decoder and device
creation and verified binding immediately before successful original gate;
wrong commit or duplicate/missing/replayed/late marker fails. Do not use
this positive-only verifier to upgrade a failed receipt. No raw media/log is
uploaded by the workflow.

Offline generator suite uses actual depth256 file:// fetch, runs all former
pre-toolchain suites plus original exact failed-source regression and new
actual prepared-source/negative marker tests, and rejects depth64, wrong
parent/trigger/path/mode/pin/tampering. It performs no Mac/device, media, age,
or network work. Synthetic log strings are only checker negatives/shape tests
and never considered evidence. A genuine native rerun remains required.
