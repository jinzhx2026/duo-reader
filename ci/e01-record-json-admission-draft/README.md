# E01 imported record strict JSON admission — dormant independent candidate

Frozen public formal parent `a622594481e9492306ef2d01b951d581f587e491`. No app source, caller, workflow, or native job changed. This candidate replaces only the existing *dormant* ImportedRecordAuthority canonical screen via a source-pinned reversible recipe. The proposed helper is Foundation-only with actual ReadingRecord, and must remain outside app targets until all owned writers and lifecycle wrappers are ready, schema compatibility and performance are independently established, and native gates pass.

## Why this stage

Current authority draft `09219c1dc7b3d4aca0a8ea861be0c3bf886da2e3` round-trips `JSONSerialization` dictionaries. Once JSON object members have been materialized, repeated raw keys can have collapsed; sorting a bridged NSDictionary and NSArray is not proof that duplicate keys, distinct key spellings, exact string bytes, or NSNumber integer/Boolean representations were preserved. This is a prevention gap found in source, not an observed user's corrupted record or actual Swift runtime reproduction.

The new read-only parser scans every raw nested member **before** JSONDecoder, including unknown fields. Decoded UTF-8 member bytes are keyed by Data; exact duplicates (literal vs escaped spelling, including surrogate-pair vs literal supplementary scalar) fail. Distinct member byte strings that are equivalent under Swift String's canonical-equivalence relation also fail as ambiguous (the current schema uses ASCII fixed keys and integer annotation indices; never merge). Values are compared as Data, not Swift String equality. Valid escaped forms, whitespace and object member order may differ in encoded output, but decoded string UTF-8 bytes must remain exact. Unpaired escaped surrogates, malformed/overlong raw UTF-8, unescaped controls, malformed grammar and extra root tokens fail.

All JSON numeric fields in current ReadingRecord, ReadingAnnotation, Extract, PassageLocation are Int, with genuine Bool separate. The lexical subset only allows exact decimal Int spellings (no -0, decimal fractions, exponent tokens or overflow); unknown future numeric schemas fail safely rather than silently change values. Only top-level bookmarks and visited Set<Int> arrays can reorder; duplicate members fail. Other arrays—including terms, annotations' evidenceTerms and savedPassages—remain strictly ordered. Parse original and actual JSONEncoder result to the typed, literal-byte tree and require equality. Missing optional fields from supported legacy records are allowed when actual Codable round-trip preserves absence. Unknown fields, explicit nulls that Codable discards, alternate annotation keys that collapse (now preflighted as canonical decimal Int keys before JSONDecoder), and any other representational loss fail; no backfill, decoding fallback, clamping, source proof issuance or silent repair. Data/base64 representation is conservatively round-tripped as exact decoded JSON string bytes.

The authority recipe removes the old dictionary screen, admits stored Data through the new helper, and preflights its own encoded target before the unchanged final version compare + UserDefaults write. An admission failure maps to invalidRecord; original bytes remain. Only absence creates ReadingRecord(). Existing raw Data compare/version semantics, range checks, cancellation and unconfirmed write behavior remain unchanged. This does not add transaction guarantees, cross-process ABA protection, durable storage or metadata/source recertification. All writer wrappers still need their separate integration.

### Bounded admission, not product data cap

Maximum scanned Data is 64 MiB, maximum structure depth 32, at most 2,000,000 parsed values; refusal applies to the entire record. These candidate bounds are conservative DoS guards, not project import limits, and no record may be truncated, recreated, deleted or overwritten when a guard refuses it. Large legitimate records and synchronous MainActor latency/memory remain explicit compatibility/performance blockers. Measure authentic shape/size distribution using only authorized data/fixture provenance before activating; this candidate is not a general-purpose JSON parser and intentionally rejects legal JSON numeric representations outside the known record schema.

## Independent verification actual scope

56 fixture controls ran in V8 using an independently implemented lexical JSON and source-shaped projection model: 9 accepted and 47 rejected, including actual repository legacy fixture source strings from `ci/KnowledgeTests.swift` and `ci/ReadCitationProbe.swift`. This is not actual Codable/Swift execution. Exact quote bytes are checked for NFD, supplementary Unicode and escaped slash/control forms. 28 exact source predicates and 28 deliberately removed predicate mutants were checked independently, plus one exact forward/inverse authority reconstruction and original Git blob identity. No private stored record, actual user artifact, app, Swift compiler, simulator or native job was accessed.

`python3 verify.py <frozen checkout root> --model` replays the pinned source checks plus the independently executable Node model; omit `--model` for Python-only exact pins and source checks. It will not change the checkout. The Swift fixture runner below is **prepared, NOT executed**, including a further actual synthesized Codable modern-record round trip with flowPosition, savedPassages, verified extract/note and exact NFD. On independently trusted authorized standalone host Swift, use the exact generated source set (Foundation-only; no app/signing/workflow):

```sh
# Run from exact frozen checkout; point draft to package folder.
draft=ci/e01-record-json-admission-draft
build=$(mktemp -d)
swiftc DuoReader/ReadingWindow.swift DuoReader/ReaderLayout.swift DuoReader/ReadingRecord.swift \
  "$draft/StrictReadingRecordJSON.swift" "$draft/StrictReadingRecordJSONFixtures.swift" \
  -o "$build/strict-record-fixtures"
"$build/strict-record-fixtures" "$draft/fixtures.json"
```

This tests the pure helper, not active authority/UserDefaults or native disk durability. Existing host source closure was verified against `ci/test_reader.sh` and actual TurnPickup definition in ReaderLayout.swift. Native acceptance still requires typed writing path tests (reject retains bit-identical old bytes, no mutation generation change before commit, successful explicit current note retains unrelated data, actual distinct PID normal reopen) and verified all callsites. Genuine legacy records beyond the two repository source examples and valid large record bounds remain unverified; a refusal is an error to display/reconcile, not permission to migrate or erase.

The exact patch recipe is separate from all future writer wrapper patches. Rebind combined output independently; never apply both to stale or conflicting dormant authority source by fuzzy substitution.
