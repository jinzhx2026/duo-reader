# Dormant separately versioned integrated EPUB product source verifier

This directory is not a native runner, workflow or release acceptance.
It verifies one future committed product source variant while keeping the
historical combined gate and all previous receipts unchanged. Do not use
its SOURCE ONLY output as a native, raw-recording or full acceptance pass.

Immutable integrated baseline:
1cede001a6f0767e31b81f4980e47b206ff31c60, tree
bee549ee1df1ceaa7c6ca7d27088e8b2815ab907. The new gate verifies exact
historical combined gate and patch bytes from this immutable commit and
runs that original verifier on the baseline in a private temporary
directory. It rejects changes to those historical gate/patch files in
the candidate ref. It does not read working-tree files for source
verification or alter the shared checkout.

A candidate must be an explicit full descendant commit. Its complete
net formal product diff from 1cede001 may consist solely of
M DuoReader/PersonalShelf.swift, with exact committed mode 100644.
All other DuoReader, Config, Share, DuoReaderUITests and project.yml
files must remain unchanged. Source is reconstructed from the immutable
baseline blob (SHA baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89) by the previously reviewed
ci/epub-resume/position.patch (SHA
63864743ce853e0ef4be88b8a41ef6b3e9998dbd519952cd49f1354a2a7c58c2).
The patch must modify exactly one file, 71 additions and 41 deletions,
with exact pure output SHA
77956f1afeb934220c76ddc456588bddcc3b2fcfa77fd110cc7b2d9ac34e0dc7.
Candidate bytes must equal reconstructed bytes. Passive anchor/AX test
markers, mode changes, and any additional product edits are rejected.
The independent scope intentionally permits documentation/other CI
changes that do not modify historical gate/patch or the formal product.
Git replace refs are disabled. History objects must be available;
a future exact workflow must use bounded fetched depth with the old
combined base, integrated base and fixture parent all present.

Persist only verify.py, test_verify.py and this README under dormant
ci/epub-resume-integrated-draft on a non-activation commit if desired.
From a repository root with the immutable baseline and reviewed patch
fixture commit 8a5f058e7f1ba52bc93ae4adb9900b196dd35a60 available:

    python3 -I -B -m unittest discover -s ci/epub-resume-integrated-draft -v
    python3 -I -B ci/epub-resume-integrated-draft/verify.py --repo . --ref "$(git rev-parse HEAD)"

The second command intentionally fails on the unchanged current formal
product and on a dirty uncommitted patch. It passes only an actual
committed pure integrated candidate. No native dispatch, workflow,
existing verifier edit, product integration or push is performed here.

Offline 16 actual temporary-Git tests passed: exact positive pure patch
commit; doc-only descendant; dirty working tree isolated from committed
verification; local replacement ref ignored; invalid/no-op/nondescendant
refs and CLI failure; altered exact source or instrumentation; extra
product add/modify/delete/project change; executable or symlink candidate;
changed patch and each historical gate/patch rejected. Fixtures start
from the immutable first reviewed patch commit, so tests also work on
a future integrated variant without needing to mutate that product.

Native functional restoration, stage-aware return, original encoded
video ledger, TXT/DOCX shared reader regression and release approval are
separate gates. Prior authenticated raw timestamp failures remain
failures. This program does not retroactively reclassify any receipt.
