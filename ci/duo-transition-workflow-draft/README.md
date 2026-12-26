# Dormant exact-parent native Duo paired transition activation

No workflow file has been activated. Commit these three reviewed dormant
generator files with **[skip ci]**, no product or live workflow change, then
use the exact current parent SHA from a full repository checkout:

    parent=$(git rev-parse HEAD)
    out=$(mktemp -d)
    python3 -B ci/duo-transition-workflow-draft/build_wiring.py --parent "$parent" --out "$out"
    python3 -B ci/duo-transition-workflow-draft/test_wiring.py --parent "$parent" --wired "$out"

Only after the tests and authorized separate activation, copy exactly the
generated .github/workflows/duo-transition-d09.yml into the repository and
commit with:

    Verify actual native Duo TXT outer-inner-outer transition [duo-transition]

The workflow uses the shared serial free xcode-27 group, exact parent,
one workflow-only newly added path, repository/public branch/attempt-one
checks, current reviewed v3 recipient, bounded 128/256 shallow depth, exact
first-parent distance guards to both product and candidate ancestors,
formal product tree identity, reviewed paired host/test/decoder/parser/
receipt/donor pins and all tracked support file checksums. Never fetch
unbounded history or bypass missing exact ancestors. The original reviewed
native paired runner is unchanged; it requires actual Duo 27.3, toolchain
27C47, hinge 0→π→0, the real TXT Files import and exact endpoint controls
and original text.

Only after the native runner succeeds, the generated after-success gate
requires exact case, exactly four named originals, unchanged
duo-transition receipt allowlist and a second full paired validation
(including strict raw encoded sample tables and all decoded native PTS).
Any failure is sealed as failure, never converted to pass. The distinct
transition_host.py seal uses the existing duo-transition allowlist;
the single upload is d09-duo-transition-RUN_ID containing only
object.age (current v3 recipient). Keep native raw originals, logs and
XCResult private. Independently verify the authenticated ciphertext with
ci/receipt/verify.py --kind duo-transition and review actual originals.

The host already correlates exact Xcode summary device name/UUID/OS build/
architecture and native boot, invocation, hinge marker and dual mappings.
The retained raw XCTest cover requires known historical attachment identity
and a plausible capture-start timestamp. The current closed native
summary's **deviceName** is DuoClosedFiles, while the existing historical
attachment gate requires iPhone Duo; current paired attachment metadata
has not yet been observed. Do not broaden the identity gate in advance:
if actual metadata differs, retain the failed private receipt and review.
Missing LCD-1, a completion timestamp, wrong attachment name, duplicate
raw PTS, missing decoded samples, wrong dimensions or insufficient
metadata coverage likewise fail closed. Track-duration/decoded-span
difference exceeding 1 second remains a conservative paired restriction,
even for a sparse VFR tail. No optical synchronization, physical hinge,
half-fold, smoothness, upside-down or audio claim is supported.

Offline wiring tests use an actual local file-URL shallow fetch of an exact
synthetic activation, verify all pretoolchain tests without executing any
native command, reject insufficient depth/wrong exact distance, pin drift,
wrong parent and extra activation path. They also execute the generated
post-native check on synthetic metadata-only fixtures and reject any
extra original or duplicate raw PTS in each of four originals, preserving a
failed native result. This is not native iOS execution or actual evidence.
