# Dormant account-only compile follow-up

Actual 51965052189 passed E06, D05, D06, B08, C-audio, D10 helper + plan,
shared-reader. Actual 51966622768 passed corrected collection compile,
original pure assertions and local URL shape; host Metal installation and
probe worked, XcodeGen failed "Couldn't find current username" before app
compilation. Neither run proves app compile. No fixture rerun or new
fixture claim here; both historical runs remain exact pinned commits.

The already successful duo-inner-compile-recovery workflow used USER
from /usr/bin/id -un under env -i. This fresh variant restores that
effective account and LOGNAME only; validates against the account
database while preserving exact stripped environment and prior toolchain
commands, source gate, once-only generic simulator app/extension/test
bundle compile, output and compiler input checks, private encrypted-only
bounded diagnostic log, first-attempt exact one-path trigger. No product
change, app installation, XCTest execution, IPA, or native receipt claim.

Save as ci/modular-compile-account-followup-draft and commit dormant files.
Generate against actual exact latest parent, in complete history:
    python3 -B ci/modular-compile-account-followup-draft/build_wiring.py --parent "$parent" --out "$out"
    python3 -B ci/modular-compile-account-followup-draft/test_wiring.py --parent "$parent" --wired "$out"

Output only .github/workflows/duo-six-module-compile-account-followup.yml.
Exact trigger message:
    Compile six frozen modules with verified runner account [duo-six-module-compile-account-followup]

Separate final marker FOLLOWUP_ACCOUNT_AND_APP_COMPILE_ONLY OK.
Linux offline checks do not establish real XcodeGen or application compile.
