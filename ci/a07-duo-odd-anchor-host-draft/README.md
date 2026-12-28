# Dormant A07 Duo odd-anchor cross-boundary host test

Test-only follow-up to the exact A07 progress-preview candidate. The existing
host fixture covers ordinary single-screen orientation and same-spread Duo
layout keys, but does not combine a nonzero odd leaf anchor with a pending
preview and axis change/fold/return. Existing hinge windows exhaust
anchor/axis without pending preview. No new product defect or native pass
is claimed, and existing tests and immutable workflow are unchanged.

A fresh synthetic 12-page projection starts with zero-based anchor 5 (page
6), spread base 4 (page 5); the pending 11 (page 12) must not take effect
after axis transition while both layouts are spreads or after fold/return.
A new explicit axis-matching confirmation to zero-based 9 (page 10) is legal;
visited reflects only committed leaves. Six model checks pass, three deliberately
wrong models (spread-only equality, anchor reset to base, recording preview as
read) score 1/6, 3/6, 1/6 respectively.

```sh
python3 -B -O ci/a07-duo-odd-anchor-host-draft/verify.py /path/to/public-repo
node ci/a07-duo-odd-anchor-host-draft/model.js
```
Exact prior fixture applies and reverses in disposable scratch. Formal public
support hashes and the dormant ordered source patch are pinned separately;
the earlier ordered candidate's actual postimages of ReaderScreen and
ProgressPreviewDisplay must be verified before compiling this host fixture.
No source change or Swift compilation, model fixtures do not establish
SwiftUI event order, actual page presentation, persistence, hinges or gestures.

Actual Duo native acceptance separately requires genuine cover page 6
via normal controls, real unfold/axis, pending scrub to 12 without Done,
real axis change/fold returning to anchor6 (not base5), no stale preview
or unconfirmed visit, then explicit confirmation to 10 and fold/reopen.
Derive expected visited from actually presented pages including startup, don't
seed or force the synthetic set; record original continuous evidence and actual
persistence. Ordinary phone rotation evidence cannot substitute for Duo.
No App, sign, cloud, recording or product source modification.
