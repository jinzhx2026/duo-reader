# Dormant DOCX nonzero semantic restoration regression (source-only)

Existing short Harbor.docx remains unchanged and retains its limited
11-row content-reopen claim: it allows scrolling after reopen, and
persisted anchor 0...10. It cannot prove nonzero restoration if rows fit.

The new synthetic HarborAnchor.docx derivative starts with exact original
Harbor bytes (SHA 8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2).
Only word/document.xml member payload changes: insert 18 unique extended
body paragraphs before sectPr. Every other member payload including
footnote, original picture and relationships is byte-identical. Deterministic
stored ZIP, 834603 bytes SHA f25eba022b3545150b0073cd4c1b92a0b8ec857fd103dbc584af3271de551898.
Expected semantic order 10 original body rows, 18 added rows, original final
footnote = 29; native exact parser/host staging must independently establish
this and original heading mapping before any runtime invocation.

fixture.py generates the new file exclusively; source.py derives distinct
donor, project resource and XCTest source from original pinned real Files
case. Preserve donor save system picker, actual app Files selection, inventory
and normal tap; new filename HarborAnchor.docx. Actual manual scroll must
produce a measured nonzero first visible semantic row 10...25 with initial
row excluded. Exact label and geometry required before close; original
reader and normal return/tap path, no scroll after reopen, same exact label
and visible target and initial row excluded. Test uses actual dynamic anchor,
not predetermined storage or injected navigation. No fixed coordinate tap
substitution. UI case name retained in isolated checkout for existing strict
single-phone gate; distinguish new fixture and separate workflow/receipt.

Passive source-only observer targets precisely the new digest filename:
after original keep() at close, write measured row only if requestedParagraph
nil and actual readingAnchor matches persisted value; after geometry-driven
readingAnchor update on reopen write actual matching requested/persisted
target only if prior close marker exists. It does not modify reader state,
call keep again, scroll, seed defaults, or alter hit behavior. Apply to pure
baseline or exact existing EPUB restoration postimage BEFORE adding original
DOCX Files lifecycle markers; pin both transforms before any activation.

No native harness wired: future independent preparation must bind generated
fixture bytes, donor/resource, unique picker basename, recipient callback
match, actual complete catalog/source digest, fresh device, and exact
isolated product (baseline vs position.patch explicitly). Collector must
verify original imported bytes and lifecycle as old DOCX, plus unique actual
target/reopened markers in run.log, bounded one-byte close/restored anchors
equal each other and exact log target (10...25), UserDefaults same nonzero
integer and actual final target/initial exclusion, no post-reopen scroll.
Reject missing/zero/wrong marker; no source/provenance claims from this case.
Strict original HEVC/decoded encoded ledger and protected receipt remain
mandatory, not implemented or run by this draft.

Offline three tests passed: exact deterministic derivative/unchanged other
payloads and inserted XML sequence; exact original pinned donor/route source
with normal tap/no reopen scroll; passive source transformation leaves
existing keep/scroll calls unchanged. No Swift parse/build, native parser,
XCTest or receipt acceptance claimed. Test source may require native timing
adjustment; do not promote uncompiled draft. Distinct source only,
no product/shared harness/workflow modifications or push.

## Subsequent dormant read-only collector and native parser probe

collect.py verifies exact native parser report for actual direct and
snapshot routes, all 29 rows and exact heading map 0:1,2:2, stage bytes,
actual imported original, unique fresh catalogue and real lifecycle,
exact phone and one passed XCTest, ordered dynamic target/reopen markers
10...25, matching passive one-byte observations and saved integer. main.swift
uses actual ImportedBook parser/staging, but it is uncompiled; pin real
native toolchain, source and report authenticity before activation. Six
synthetic offline collector tests pass; no native or strict original proof.

## Dormant detached preparation and actual parser invocation

The isolated Python entrypoints need their pinned local module directory
available; do not run bare python -I script.py without it. From exact
clean detached repository root (replace PATH/arguments for each entrypoint):

    python3 -I -B -c 'import sys,runpy; sys.path.insert(0,"ci/docx-nonzero-anchor-draft"); sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name="__main__")' ci/docx-nonzero-anchor-draft/host.py --report /fresh/private/parser.json

Same explicit isolated invocation for prepare.py --disposable and collect.py
--data ... --proof ... --parser-report .... The host requires actual Darwin
Xcode 27.3/27C47, reviewed ZIPFoundation commit, bounded actual compile
and two native parsers/staging. Linux refuses native execution. Host report
must be fresh, bounded regular JSON in private temporary storage; retain
exact report digest/bytes before and after native, bind exact JSON plus
digest into the private run.log and unique actual run/commit/case binder.
Execute host before prepare and native. The exact preparation requires a
clean detached formal checkout, reconstructs pure EPUB position postimage
then applies only digest-specific passive DOCX and lifecycle markers,
unique donor/resource and real test, pinned eight generated paths. Native
summary must be emitted before read-only collector and before exact device
cleanup; write checks exclusively, gate strict original exactly once only
after actual reader/collector/decoder succeed, then unchanged ciphertext
receipt with fail-closed result. Do not pass a fabricated report or publish
parser report separately. Native host/Swift/recorder has not run. Root
re-tested all 12 source/collector/prepare offline tests.
