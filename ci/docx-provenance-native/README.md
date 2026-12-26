# Native DOCX passage provenance diagnostic (draft)
Scope: runnable real Files donor -> product import -> reader -> source context -> same-length valid ZIP mutation -> stale-context rejection -> search warning and no hit -> exact restoration -> retry -> recovered source. Actual source digest and actual persisted reading record/anchor are independently compared at every checkpoint. No launch seed flags; no fake IDs; no changes to formal product.

**Not native-verified yet.** This is the search slice; Atlas citations, genuine dwell evidence, recycle semantics, TXT/EPUB/PDF regression acceptance and video receipt are intentionally separate gates. The isolated XCTest result plus stage digest/record metadata are diagnostics only; do not report native PASS until all six stages, xcresult summary, and dedicated device cleanup pass. No public raw runner logs or receipts are required for this draft.

## Execute on a Mac with Xcode 27.3 (build 27C47), iPhone 17 iOS 27.3 and XcodeGen
Place these files under e.g. ci/docx-provenance-native/ in a reviewed commit. Create an independent clean disposable checkout under system temporary directory or RUNNER_TEMP. Checkout must already contain integrated combined format candidate and unchanged provenance patch (SHA checked on prepare). Set DEVELOPER_DIR for Xcode 27.3 as usual. From checkout root:
```sh
export DOCX_PROVENANCE_DISPOSABLE_ROOT="$(pwd -P)"
python3 -B ci/docx-provenance-native/test_harness.py
bash ci/docx-provenance-native/run.sh
```
If merely validating files from /tmp, substitute absolute path to this folder in commands. `prepare` modifies only that explicit temp checkout, copies exact donor source/resources and generates UI test from previously proven actual Files picker helpers. It applies candidate only after a clean-tree and SHA proof.

`run.sh` creates a UUID-named dedicated simulator (no reuse/booted user device). It fails on wrong toolchain, boots/checks fresh reader absence, installs only donor, invokes exact test on dedicated device with parallel testing disabled. Host checks simulator name/UDID/type/runtime, exact `simctl get_app_container` app and runner manifests, actual picker callback, one catalog entry, canonical known source, no symbolic paths, regular one-link file, and exact source bytes before and after every mutation. Original and mutation are both valid ZIP with same 34090-byte length and identical document + footnotes XML. Replacement is atomic and restores only exact altered synthetic bytes; even test failure gets guarded restoration attempt and dedicated-device deletion. Read-only stages compare raw persisted reading JSON and exact paragraph anchor without a new reader invocation. The UI specifically asserts all 11 real imported paragraphs and exact D09 source; after restoration it asserts same original.

Evidence: docx-provenance-proof/stages.jsonl (six stages with digest, exact record digest and paragraph only), Phone.xcresult, summary.json. Preserve privately if desired; this draft does not package or upload. `DOCX_PROVENANCE_SEARCH_NATIVE_PASS` is emitted only on successful exact test summary; final run exit must also succeed (cleanup).

For project cloud execution this remains diagnostic-only until a reviewed
encrypted receipt and original-video wrapper is added. Never upload raw
xcresult, logs, stages or screenshots publicly. A host control/test pass by
itself is not complete native acceptance; no bypass of current proof rules.
