# Dormant curated E02 quote-layout-only admission

Owner 814e391 independently tested exact quote matching boundaries (18/18
Swift host cases); its README explicitly leaves actual iOS interaction and
uncut original readability pending. This separate source-only candidate
does not duplicate those helper tests or change products.

Actual V3 52140442743 is an authenticated failure. Quote count=1,
exists/enabled/exact label, its AX frame fits the app and scroll; it was
not hittable. The editor also existed/enabled with a contained AX frame
but was not hittable. Heading and scroll were hittable. Non-atomic AX
observations cannot establish visual readability, blocked overlays or
successful taps. The prior exact V3 diagnostic and receipt remain frozen.

This candidate starts from the exact ordinary V2 generated source
38704c5cc8e8ef334c21d91757a115b5af97989aeae72205a5e360333b9fe43e.
It replaces only the old static quote hittability assertion with a read-only
exact unique label and finite positive containment in the sole existing
scroll and app frames. Same 40s existence / 12s readiness budget and
0.15s polling as old test; no extra gestures, coordinate fallback,
fixed wait or alternate pathway. Its new single preliminary marker
explicitly does not mean optical readability. New exact postimage:
045a3fd40975cdabdb02d666720b66080feb6b2cb5e6d72c45d19ceda208780f.

The actual original double tap and geometry, heading hittability, existing
editor readiness, ordinary tap/type/save, actual reopened text, font
change/cold launch, original anchor and subsequent UI actions are unchanged
byte-for-byte. Actual editor hit must still succeed under the existing
timeout; V3 suggests this may still fail, which is useful evidence, not
a reason to bypass it. The same existing test doubleTapActual function
is called twice, so a later native positive must bind exactly two ordered
preliminary markers, not one. No new product/source integration or runner
is supplied here.

Future independent receiver must preserve all prior exact source, generated
scope, record, decoder, two uncut original MP4 and raw sample/PTS, gross
span and cleanup gates; bind exact changed test and both ordered markers.
A separate optical review must see the complete quote (not automatically
inferred from full AX label; ReadingNote has lineLimit(4)), actual editor,
save, reflow and reopen in original footage. No promotion of V3 failure.
Owner's broader normal-storage note/toolbar/atlas source-return acceptance
remains separate; this candidate only tests the existing curated Canvas
note path, not the new toolbar or Atlas jump.

Offline source tests, 2/2 pass (3.256s Linux, exact 814e391):
    python3 -B ci/e02-note-quote-layout-draft/test_check.py "$PWD" -q

No Swift compile, simulator run, workflow activation, receipt or optical
acceptance. Test asserts exact byte-reversibility and unchanged interaction
gates; not a claim that CGRect or XCTest ran on Linux.
