# F03 literal original-navigation UTF-8 identity · dormant candidate

This narrow source-only draft freezes the current public validation
commit `0b78d32e23ecefcbf0e9c94340d72cfd6d10b39d`. The formal
`CollectionPassages.original` and exact selected F02/F03 worker
both still validate the returned source paragraph against the cached
`Match.text` with Swift String equality and the selected source slice
with the same canonical equality. Swift String equality permits
canonically equivalent, byte-distinct Unicode spellings. The context
screen renders `highlighted(match)` from the cached text and range, not
the freshly verified paragraph. This could silently present a cache
spelling as the exact original even after a successful source verification.
The prior F02 immutable one-read snapshot fix remains necessary and
unchanged. Neither a known real user corruption nor a real UI reproduction.

Actual local SQLite 3.55.0 reproduction used the exact formal schema,
FTS/triggers and selected count witness in memory. A synthetic ordinary
SQL edit changes a composed café suffix to its decomposed spelling
outside the matched literal. Count, one contiguous integer position,
revision, and the source-selection FTS candidate are unchanged; FTS
rank-1 external-content integrity passes because its index tracks the
changed cache text. Then the old-vs-exact NFC/UTF-16 **Python model**
reproduces old acceptance versus new rejection. The synthetic mutation
is not claimed to arise naturally, and no arbitrary-corruption repair
is proposed.

The sole changed guard requires identical UTF-8 of the normalized
parser output and cached paragraph, plus exact UTF-8 of the selected
source slice and the captured literal phrase. The existing
`NSString.range(of:options:.literal)` query matcher, literal
case-sensitive semantics, result ordering, F02 source digest/stamps/
snapshot checks, source-range conversion, context window, reader route,
database and history writes do not change. The check is exact at the
parser-output boundary only: legitimate decoding/normalization by the
parser is preserved; it is not an assertion that UTF-8 text equals the
raw file/EPUB archive's storage bytes. Canonical-equivalent user input
search behavior is not changed by this candidate. The slice guard also
defends inconsistent Match data; ordinary .literal matching should not
generate a canonically distinct selected phrase.

Two alternative patch representations of the same two comparisons:
* formal 766d0d15a708c68fa046060d8f059cabae3c05aae7839dbe0f306158c6c6b8b9
  → 74476653a91de8b77fc2dd5fd5389cbdf1b6b6104de7fcccb5edb8fc597ead2c;
* exact selected b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174
  → 2ddb1ae7c70d9cd6ce10282406ddc6efd129ad496b2e087d976db9ca89ee7850.
Use selected.patch only after the exact F02/F03 minimal integration
patch cee0d895891a5b1d4920d89cd01fbc69595c36ffd08981bf0ae0a6aa62594f45.
Do not apply both. F03 position-domain changes PassageIndex, not this
worker; any further composition must recheck exact input. Neither patch
is applied to production here.

Run `python3 -B -O ci/f03-original-utf8-identity-draft/verify.py /path/to/repo`
from the reviewed descendant. It reads immutable Git content, checks
current HEAD's four support/package paths, exact alternative diff files,
exact reconstruction and inverse, the cached display expression, 11
synthetic NFC/UTF-16 positive/negative controls and in-memory SQLite
integrity reproduction. These Python/SQLite checks actually passed
against exact connector-fetched Git source in a read-only local
environment; the file-based Git wrapper can be replayed after materializing.
Swift is not available in this environment.
`CanonicalGuardCheck.swift` is an unexecuted standalone Foundation-only
future fixture for the true Swift comparison/NSRange semantics.
Actual selected-worker Swift compile, search and revalidation route,
real Files and original optical video remain separate requirements.
No App run, host signing, native workflow, user data or product changes.
