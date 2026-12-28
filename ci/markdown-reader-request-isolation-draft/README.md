# Dormant Markdown reader request isolation review

This is a source-only follow-up to the existing detached reader mode review
from 20bddffb0c16ac467b024e99afc4627a7adc2e8c, not a change to formal product
sources, import, the Apple standalone reader decision job, or a native result.

An ordinary error from a cancelled detached file read currently bypasses
the post-read cancellation check; the catch writes failure without identifying
the current request. The task's captured volume ID check does not distinguish
two requests for the same volume. If SwiftUI retains State identity during
rapid switching, the old content/error can also appear before a new task starts.
These are source findings and model counterexamples, not observed SwiftUI bugs.

The proposed adjunct tags each load with a request UUID and volume ID; guards
both success and ordinary failure after the detached read; and tags visible
error/content to the active volume. Existing explicit choice, preference write,
automatic fallback, archive read, parser and source bytes are unchanged.
Apply only to the exact already-patched detached source, never a live checkout.

With an authorized complete checkout containing the original pinned sources:
```sh
python3 -B -O verify.py /path/to/public-repo
node model.js
```
The mechanical source check applies and reverses both patches in disposable
scratch, compares pinned byte hashes, and preserves the original archive
reader and explicit preference-write function. The synthetic JS model assumes
shared view state identity and synchronous commit of each represented event:
old 4/9, guarded 9/9. It does not prove SwiftUI actor ordering, cancellation
delivery or actual preference persistence. The independent Apple standalone
mode-decision job does not cover real view request-token or catch behavior.

Native acceptance after proper integration: two distinct imported Markdown
books, default literal rendering, explicit adaptive preference per book,
failure keeps content and preference, A→B→A with same-ID older request,
ordinary read error after cancellation, and no previous book error/content
before a new task begins. Use test-only synchronization if needed; record
actual iPhone UI and assert archive byte digests unchanged. No App or Files
acceptance, signing, upload or physical-device claim here.
