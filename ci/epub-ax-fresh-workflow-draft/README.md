Fresh native EPUB AX activation, draft only

Historical run 51925440287 attempt one was unassigned and cancelled, no native
steps/logs/artifacts. Attempt two was intentionally skipped by the first-attempt
event guard. Do not relax it or rerun that same historical activation.

From the full repository root, after current native work is resolved:

    parent=$(git rev-parse HEAD)
    out=$(mktemp -d)
    python3 -B ci/epub-ax-fresh-workflow-draft/build_fresh.py --parent "$parent" --out "$out"
    python3 -B ci/epub-ax-fresh-workflow-draft/test_fresh.py --parent "$parent" --wired "$out"

This generates only the new `.github/workflows/duo-epub-return-ax-fresh-d09.yml`.
The sole trigger commit is this workflow file, with exact commit message:

    Observe actual EPUB return AX after unassigned activation [duo-epub-ax-fresh]

Do not add the old workflow, handoff, any runner or product file to that commit.
The historical workflow and all 52 old pinned inputs are preserved; a 53rd pin
binds the old workflow itself. Both original and dedicated runner hashes remain
identical. The generator requires all historical support trees and product
files unchanged. It binds exact current parent and three confirmed ancestor
objects, chooses 128/256 bounded history, fails closed on ancestry drift.
New workflow independently requires public repository, correct branch, exact
parent, fresh message and first attempt only, with the same common concurrency.
The entire toolchain, native observation, strict original sample gate and
protected ciphertext seal section is byte-for-byte identical to the historical
activation. No new raw media or logs; no acceptance changes.

Offline checked against actual 11a97c0dc744f38ca840ca50adb63fb844f46524:
128 shallow history passed all three ancestor checks and integrated product
verification, 64 and 1 failed. All 78 prior unit tests passed, 53 pin checks,
YAML/Bash and same-commit exact scope. Event model rejected attempts 2/3, old
message/path, wrong repo/ref/private; actual shell rejected mixed old+new
workflow modification. Changed historical workflow, dedicated runner and an
extra discoverable test were rejected by fresh generation. No native action
performed, and no repository file was changed by this draft.
