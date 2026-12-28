# Dormant final fresh dual-PDF record isolation adjunct

Current exact test case checks both original digests, actual picker sequence,
catalog identity, per-book mode/page/font at every reopen, and final two
PDF anchors. Keep those gates and all original optical/recording gates.
A distinct gap: the old final collector ignores duplicate XML plist keys,
additional PDF anchors, or absent/wrong base ReadingRecord rows. The product's
PDFVolume.select writes the per-source base ReadingRecord for every selected
page, separate from the .pdf-v1 anchor; both should agree at end of this
specific fresh test.

Only when the same native run has verified a new empty installation and
exactly A/B system imports, call final_record.verify(data, dual) in addition
to the old checks. Not a production validator; third histories are legitimate
for users, not for this isolated fixture. Recheck original collector flags,
strict duplicate-free plist (XML/binary), both distinct anchor data, exact two
PDF suffix keys and exact two plain digest record keys, and each independent
base record page + visited set in a bounded captured preference read.
The existing collector also reads preferences; require identical bounded
reads before and after that call, rejecting observed drift. This is not atomic
collection or proof against unobserved changes; supply a frozen evidence tree.
Count order of Swift Set output is immaterial. A must have visited 0,1,2 and
end at 2; B visited 0,1 and end at 1. Notes/bookmarks/flow absent in this UI.
No user settings are modified and no raw data is printed; output is only
digest. A reread of earlier checks is not a proof of intermediate checkpoints
or cold launch; receipt wiring would need independent review.

Tests pin exact public HEAD 4723c5f0ddc4926ee19943c4a4f91606c5acd72d and hashes of
old test, original final collector and relevant production source. A/B
fixtures stay byte-identical to original. Existing test fixture A1=B1 and
A3=B2 render identically; current book identity relies on real Files,
catalog, separate bytes and distinct page totals. Do not edit those
fixtures or replace prior evidence. Future independent source identity
contrast may add separate synthetic PDFs with unique A/B terminal-page
headings and unique text landmarks plus different counts, verify exact
bytes and per-page visible original/flow source markers; do not infer them
from this test. No new UI/Apple/native or visual result.

Run: `python3 -B test_final_record.py /path/to/clean/exact-repo -v`.
Synthetic fixture invokes original actual collector on each negative and
then requires new failure; flags and old validator remain unchanged. Also verifies observed preference
drift around the old collector is rejected. 15 synthetic tests; no App.
