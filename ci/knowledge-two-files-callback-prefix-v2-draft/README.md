# K2-STRUCTURAL-2 immutable full callback prefix

Distinct source-only follow-up to frozen 6edafba K2-STRUCTURAL-1. Do not reinterpret or modify old receipt or activate a workflow.

Concrete old behavior reproduced against exact public actual State: TXT export stage callbacks [10,12] accepted and committed at request20; EPUB export stage retained identities but changed first previous callback epoch 10→11, then appended actual expected identities at22/23, request30; old State.validate accepted. Its independent 13-step state replay also accepted a modified earlier callback time in only one stage after coherently rehashing state and ACK metadata.

New exact rendered host remembers complete canonical normalized callback row bytes at every committed ACK and requires byte-identical prior prefix before every later stage validation and commit. Callback identities and timestamps are preserved; newly appended rows still obey the existing exact chronology and state checks. Same corrected State and replay call path for live host and private independent replay. Exact previous lifecycle remains byte-identical, but loaded with new host factory and K2-STATE-3 integration identity incl. exact changed host/replay and revision SHA. Exact host postimage 69a2e377465e395053eee32034b34400c3f4b0a93f6e34766caa83618a465b4e; replay postimage 8342f93acc117cdb7918fd0e684cae1701e971f9eea13e201f974736b9bfed50. Original generated raw audit and strict original sample/event/cleanup checks unchanged. Distinct K2-STRUCTURAL-2 adapter reuses old exact canonical USTAR transport only, refuses old identity; result remains structural-only, visual not-evaluated. No full native proof from event times or metadata-only synthetic movie.

Run from exact repo checkout (after later persistence):
```
PYTHONDONTWRITEBYTECODE=1 python ci/knowledge-two-files-callback-prefix-v2-draft/test_prefix.py "$PWD"
```
Six offline tests: source actual old counterexample/new rejection; actual synthetic local ACK file lifecycle all 13 and replay; old rehashed timestamp accepted/new replay rejected; changed live prefix creates no ACK; old integration identity rejected; distinct v2 bounded canonical receipt synthetic transport and v1 rejection. No real Mac, AGE, secret, push, or workflow.

Existing K2 repeatedly calls real simctl log show with 20 second timeout and multiple queries per ACK, analogous to observed D10 failure, but no K2 actual failure observed. This revision does not change log collection or speculate about D10 V6. Future wrapper must explicitly use corrected version.compile_lifecycle and receipt_v2.pack/receive. No existing K2 v1 workflow should be described as corrected v2.
