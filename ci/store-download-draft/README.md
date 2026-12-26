# D07 source download eligibility and hidden-stage lifecycle follow-up · V2

Separate from today's six-module compiler. Exact frozen development source
`32783c9084f9c797e7d42e445ce0e027c87b1001` (formal product `1cede001`);
first apply the exact D05, D06 and both D10 candidates in this order (D05 file pin cross-checked against the modular compiler manifest):

1. `ci/group-draft-d05/group-draft.patch` SHA256 `77e14d44af9df7aa92f0ba8bec5a621d1687769e6f6ce6fdb1712eca95b3e1a5`
2. `ci/source-policy-route-draft/route.patch` SHA256 `c7d011c5004313e70a3b562a9c664d3d5076316b3e54059ae0ad1096f94dce20`
3. `ci/archive-transaction-draft/archive-transaction.patch` SHA256 `2f630c85f9e405e68a0e163ebaf9c2a61d68271df10541f9c3b1126153e01815`
4. `ci/archive-transaction-followup-draft/archive-recovery-followup.patch` SHA256 `b1dad5f98549829092706007fe98397160f2e87d22035313bff5c318e2411b4d`
5. `download-lifecycle.patch` SHA256 `8409b5c6a4831f49cda03fd773cb794082747f4731f72a31547de87000a33c5b`

Exact pre/post SHA256 after dependency application:
- SourcePolicy.swift `cc81fe1e9f6dce4cb98c1c459d8978f8ae31b1a25d0b9ed02eff87546c1e9c1d` -> `6e7e10c11e4f32899ec2fe84499bc66aa0ed92dd232299cd34b9ec80d2ab16d1`
- CollectionStore.swift `da289e27d296b49c819cf2e617f30593a5001e723c9e00aa56db036751548ad4` -> `4178727b8231cda6ecb5b6ef6b8afe245fb670fec279357b01e385311641b87c`

- GroupEditor.swift (after D05) `b8f701615d7428cfab6754f8ef4e0bb3aa3bc37119fb865c6204254719a8cf8c` -> `e2d7f3d432bae2c884aa520f91976dcefa7401cf42fe6e082557233073298a37`

Concrete source-level defects: original unstructured download Task had no
region/account/network/session identity and would retry/enqueue after a
source transition. Original fetch moved directly into visible Incoming before
its awaited return, permitting an ordinary collect() scan to enqueue a
completed provider file without source metadata before explicit admission.
A 200 response with fewer than four bytes bypassed ZIP-prefix rejection and
was staged for the later importer (which still rejects it). No claim these
races occurred in actual receipts.

Independent V1 review found two further source-level counterexamples. V1
still let the explicit back button request dismissal before locator.clear()
in onDisappear; an admission between those events could pass the old
session. V2 adds an optional nil-by-default CollectionBack.beforeClose hook
before existing callback/dismiss, used only by SourceLibrary. Both existing
labels ("首页" when callback provided, "馆藏" otherwise) and both callbacks
remain unchanged. D05 GroupEditor body after CollectionBack is byte-identical.
Observed nonactive scene phase revokes in onChange, not newly scheduled
task; onDisappear remains fallback for interactive system dismissal. No
claim of instantaneous revocation before OS lifecycle delivery.

Second, an unreadable manifest locks the store at init; V1 would still
download and publish a visible provider file before a drain which cannot
start while locked. A future successful process could scan that file with
no BookSource. V2 refuses locked archive before launch and immediately
before visibility using existing "书目暂时不可写" notice; admission guard also
protects a future lock-change-after-fetch path. Hidden stage cleanup
continues; no new durable source sidecar or process-kill guarantee.

New immutable actual source permit binds locator session, generation and
allowed general/US scope. Read actual state at button tap and each download
admission/retry barrier, never infer rights from locale, never accept mainland,
local, offline, checking or shop-not-ready state. Same-scope recheck or
source-session end revokes old permit permanently; a fresh user tap is needed.
Closure/background/reopen ends the actual locator verification session:
explicitly discontinue *admission* of the pending remote transfer, with a
separate session-ended notice. This is a conservative proposed contract;
not an immediate cancellation of the in-flight URLSession (it may finish
within its existing timeout; bytes are discarded instead of entering the
library). No automatic retry after invalidation, and no rollback after a
successful synchronous admitted handoff to local archive transaction.

Actual download writes hidden private stage in Incoming (ordinary collect()
uses skipsHiddenFiles); stable permitted state immediately before synchronous
move to visible filename and enqueue with exact BookSource, with no await in
between. Rejected stale stage removed; no local import path, catalog, D10
transaction, archive ownership or rights/restrictions text changed. Existing
retry count and HTTP HTTPS/200/128MiB/ZIP-prefix constraints unchanged; short
0–3-byte body now rejected earlier; file handle closed on errors. Process
crash may leave hidden stage (not scanned); not crash-recovery or immediate
network-cancellation evidence.

Offline: `python3 -B test_candidate.py <formal-repo>` Seven tests passed,
actual fresh local clone+exact dependencies/patch/pre/post, unchanged
rights/catalog/local and archive member source, real source guard order,
invalid short payload early rejection; source-bound explicit close ordering and both labels; simulated locked-after-fetch leaves no visible stage, plus locked-before-launch guard. Synthetic event ordering is not actual device scheduling. `bash run_swift.sh <formal-repo>`
compiles actual pure policy/permit and synthetic Foundation hidden staging
checks on Swift-capable host; local Linux executor has no Swift compiler and
exits77. No live network, external book, device, CI, push or native compilation.
Future native test must use independent local synthetic URLProtocol response
with deterministic release barriers at initial transfer, before retry and
before completion, actual explicit close before disappearance, region/session invalidation while pending, unreadable-manifest lock at launch (test-only late lock fixture if available; production lock currently occurs at init), zero
visible staged/incoming rows, unchanged actual local entries, exact eligible
single source metadata and duplicate, without fetching protected books.
