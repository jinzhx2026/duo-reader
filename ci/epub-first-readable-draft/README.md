# EPUB first-readable restore boundary (offline)
Exact product 1cede001 PersonalShelf and exact held prior recovery patch
8a5f058e are checked and reconstructed in isolation. The +3-line
guard in that prior patch's retry completion requires only for EPUB
that the preferred requested row is also first independently readable
row in the unchanged actual viewport. It reuses the original
VisibleReading helper, scaled em, original no-animation top scroll and
40 x 200ms upper bound. Existing request/cancel/lifecycle paths and the
baseline itself are untouched. Compared to the prior candidate the
non-EPUB condition is equivalent. This is NOT a product integration.

    python3 -B test_candidate.py /complete/exact/public/repo -v

Five Linux tests: historical exact source, inverse, changed input
rejection and a mirrored rectangle model; earlier paragraph 15 still
visible despite the first document row absent; sliver/chrome; exact
scaled threshold, short/offscreen/empty and order. Model is not
compiled Swift, SwiftUI layout, trusted native behavior or original
sentence recognition. A screenshot/test that desired paragraph exists
or no first paragraph is visible still does not prove first readable
sentence. New native accept needs actual Files, unchanged fixture/spine,
same nonzero original sentence before close, stage-aware actual shelf
return and idle, same book re-open/no hand scroll, targeted untouched
same-run HEVC with strictly monotonic PTS/full required action span and
visual review, and strict device cleanup. Do not change historical
receipts, rerun old invalid activation point, stitch separate runs, or
claim the prior failed artifact passed. Do not combine with the shared
TXT/DOCX reader without their existing separate behavior regression.

Independent full-history offline replay: this new suite 5/5;
`python3 -I -B -m unittest discover -s ci/epub-targeted-resume-draft -q`
5/5 and the same command for `ci/epub-resume-integrated-draft` 16/16.
These are source/model tests, not the actual device acceptance. Exact
derived source SHA-256
`81154923b30228992a5d12706b2331bf394b5bb74faf7d2a92006dc09e0d4ca3`,
generated only to a caller-supplied absolute path outside the checkout.

Near the document end there may be too little content below the target
to top-align it without fabricating blank space. The unchanged bounded
scroll may stop with preceding readable material or its old fallback;
this source review neither forces final alignment nor changes scrolling
or timing. All fabricated geometry is a surrogate, not observed UI.
