# Strict copied Word admission, dormant integration fixture

Exact baseline c30c587b2da6c59f289ae9d937a1f55b44db6c1b, tree 6b91a18dfdf538e52d84b5ad611dfea25d444e5f. Uses the actual newly executed Linux descriptor source (run 52715856110 job 163149171758, 15/15) and existing actual PendingFixtureStore. Uses the exact reviewed Word core preparer/fixture from 8011905cc79b51ffd793dcbffdabcd9c748cc6c3, earlier stock full-core proof 52242829656 and explicit candidate source postimage 00ad2bf3566046c54b86a22cb75d8705e6cc7fb3. No new package or Apple dependencies. Exact old donor preparation reads immutable cced1c9c4f49d03d02eed122964544a70c40f998, so fetch that precise commit as well. The previous preparation rechecks all pinned stock shape/core/recipe/builder, candidate inverse and deterministic valid ZIP part preservation. The new wrapper verifies exact old fixture suffix and removes only that suffix, appends the new fixture in the same Swift file as the private WordPackage, emits existing capture/store code unchanged. No source activation.

## Run on approved isolated Linux Swift 6.4.3 (not yet executed)
```sh
python3 -I -B ci/d04-strict-word-admission-draft/prepare.py /path/to/public-repo /fresh/private/out
cd /fresh/private/out
test -r /usr/include/zlib.h
swiftc -swift-version 5 -parse-as-library -I . WordCoreWithStageChecks.swift StrictCopiedSourceRead.swift PendingFixtureStore.swift -o check
./check original.docx alias.docx expected.json
```
Require fixed source preparation marker D04 STRICT COPIED WORD SOURCE VERIFIED and terminal D04 STRICT COPIED WORD ADMISSION SYNTHETIC OK 6. Use the same prior approved no-network read-only Swift container after source preparation, exact authorized public clone, no user data or output uploads.

Actual full WordPackage/WordFlow reads the existing deterministic synthetic long original (837195 bytes SHA256 19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486) and the valid ZIP containing one extra uppercase WORD/EMBEDDINGS/note.xml alias. Test creates a private mkdtemp synthetic source and separate owned pending root. An immutable fixture-only pair is minted in one captureAndStage call from same-descriptor captured Data and the receipt for staging those exact bytes. Strict parser takes that pair only; checks actual retainedObservation before and after both successful and failed parse. It never reads a stage URL separately or uses generic receive. Six controls:
1. Strict original accepted; exact 29 rows and 2 headings, stage retained.
2. Strict alias .invalid; stage retained with exact bytes.
3. Independent legacy default alias accepts exact old rows/headings; not a fallback or admission.
4. Existing stage collision rejects before parser and conflicting bytes unchanged.
5. Duplicate stage request rejected before parser; original retained.
6. Same-byte replacement of known stage, original retained under distinct fixture name so inode cannot be recycled; actual retainedObservation refuses before strict parser. Original and replacement remain exact bytes.
Verify all selected synthetic copies, accepted/rejected stage bytes, fixture-held/replacement bytes and unaffected stage witnesses at completion. Exactly two strict core calls; legacy call separate. No mocked parser or fake catalog commit. This only proves this synthetic composition, not storage durability, actual iOS scope/owner, a completed catalog transaction, or native Files/reader. Strict production caller, no-clobber catalog generation/CAS and recovery remain HOLD; full actual EPUB ZIPFoundation integration not covered.
