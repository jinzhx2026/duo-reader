# D04 selected-rack consumer · narrow cue-cleared successor

Exact already frozen combined36 compiler/source candidate
d72dc1d11caea608b84f4da52fc38a77b97fc023, previous source map
72cabae89b953a923a65e2849b21592571e7a33000ea5901a139a84560092c54.
The previous 36 product path candidate remains unchanged, not claimed
actual compiled or native. This successor has the same 36 paths, with
only LibraryView.swift after the already applied D04 consumer patch:

    pre  1e1bf8f9d025257238b8bf4fc1aa8ca2083459dc7b5b9034b525d2ff0dc78826
    post dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc

New canonical final-map SHA256
29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f.
All 35 predecessor postimages remain byte-identical. Patch SHA256
832670915a381d88e2a4cbdc37c766addf4237c2e11d82023b611a76747e3a0d.

## Confirmed source counterexample, not an observed native result

In actual prepared product, select upper rack B (last custom-group
book), enter personal management, confirm archive B. The existing
D04 producer declines the invalid focus, sets removal cue, arranges
five remaining racks and bumps revision. The new consumer would
clear B if management immediately dismissed. But management itself
offers its actual collection-trash NavigationLink to RecycleList.
If the user confirms permanent removal of that just-archived owned
book, CollectionStore.purge calls change with a bin-only edit.
Actual change arranges and increments revision again, resets focus
and cue to nil/empty, and emits no new cue because live volumes/groups
and automatic/order values are unchanged. After nested back and
outer management close, old D04 consumer's !cue.isEmpty guard
skips stale rack repair: B remains selected and the real visibleBooks
filter still targets deleted direction. This is reachable from actual
product controls, not a simulated direct model mutation, though no
native UI has been run.

Successor decouples stale selected identity clearance from textual
cue when no new focus exists, and only on changed revision. Existing
nonempty cue/valid focus precedence, explicit personal book/reading
route, unchanged valid selection, picker roundtrip, resume tour,
plaque text (no new empty cue assignment), steering and scope remain.
In exact source-derived 16-row Boolean truth table only one new route
is admitted: changed revision, empty cue, nil focus, stale selection.
No archive, purge, file, preference, recovery or UI behavior changed
outside this dismissal branch.

## Offline review and future integration

    python3 -I -B ci/d04-consumer-purge-followup-draft/test_candidate.py <repo-root> -q

3/3 pass: exact d72dc1d disposable source reconstruction, complete
36-path hashes and patch reversal, actual archive/purge/arrange and
nested navigation source chain, actual extracted old/new branch
truth table with explicit route and cue preservation. No Swift here.
New native two-action check later should use only disposable synthetic
or authorized imported originals and exercise actual archive,
confirmed bin purge, navigation back, outer dismiss, selected rack
cleared and surviving A retained; do not claim physical or native
result from these source checks. No existing compile workflow
modified. Future compile successor must bind this new exact source
map rather than silently substituting it into the frozen old36 gate.
