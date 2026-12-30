# Unchanged visible keyword field: existing category edit boundary (held)

Pinned: DuoReader/GroupEditor.swift `8309ee2bb5c605ccfe71a1b6f56d5e8b90a0fa3f`; DuoReader/CollectionStore.swift `523db497f38d35e92b6376ee8553f51204928efb`; ci/group-draft-d05/group-draft.patch `acb793e506af812363b85f96ad80839f82f03385`.

Existing editor initializes one string by joining words with Chinese comma. Save unconditionally splits delimiters, trims, lowercases and deduplicates; the held draft still normalizes non-inbox existing categories. The value model permits arrays not necessarily produced by the current editor. Suggest scores each word (title 5, other text 1), ties retain first strictly higher score.

Pure projected counterexamples (no actual persisted data, UI, catalog, or mutation):
- A first, words ["deep,space"]; B second, ["deep"]; hints "deep\nother". Before A=0/B=5 => B. A name-only save with identical displayed keyword bytes can split A into ["deep","space"], A=5/B=5 => A.
- B first ["orbit"]; A second ["Orbit","orbit"]; hints "orbit". Before A=10/B=5 => A. A name-only save collapses A to ["orbit"], A=5/B=5 => B.

Future scope: existing non-inbox edit with exact unchanged displayed UTF-8 bytes versus initial joined projection should retain original words; deliberately changed keyword bytes use existing normalization. Do not use Swift String canonical equality to infer exact byte identity. Explicit edits returning to the identical bytes are no-op unless a distinct normalization action is requested. Create normalization and inbox hidden words remain separate; retain current stale/validation guards. Test canonical ordinary data, both projected score cases, explicitly changed delimiter (e.g. ASCII to Chinese comma), inbox, create, stale rejection. No actual old data asserted; only source-level projected controls, not compiled or run. No product edit or storage work.
