# Dormant EPUB OPF duplicate manifest ID correction

Input e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d, class-local candidate postimage a1c92d4b075dc7b58221dcfe29f1dc013ccdeeba. Exact stock parser's Swift dictionary silently overwrites duplicate OPF item's ID and can resolve a later chapter instead of the earlier one; reject this ambiguous malformed manifest before exposing any text. The additional check applies only to items whose namespace URI is exactly the OPF namespace, including canonically equivalent Swift dictionary keys. Non-OPF delegate behavior is not changed. No change to formally admitted ordinary books, source bytes, paragraph normalization or persistence. Existing malformed legacy books may become unreadable under a future activated parser; never delete them or migrate offsets automatically. This draft is not active.

Run source-only host test in a trusted Linux Swift 6.4.3 / FoundationXML environment using an authorized complete public checkout:

```sh
python3 -B ci/epub-opf-duplicate-manifest-draft/prepare.py /path/to/public-checkout /fresh/private/scratch
swiftc -swift-version 5 -parse-as-library /fresh/private/scratch/main.swift -o /fresh/private/scratch/check
/fresh/private/scratch/check /fresh/private/scratch/book.opf
```

Exact preparation and result markers: DUO_OPF_DUPLICATE_MANIFEST_PREPARED and DUO_OPF_DUPLICATE_MANIFEST_SOURCE_FIXTURE_OK. The fixture uses unchanged public synthetic donor from the pinned builder; no user documents, network or ZIPFoundation are needed. The renderer checks exact Git blobs, before/after class edits and inverse, and original deterministic donor digest/ZIP member set before reading its OPF entry. Actual host test must prove valid donor unchanged, stock later-wins in both orders, identical duplicate and canonical-equivalent ID collision, all four exact candidate .invalid, and non-OPF scope unchanged. This is actual FoundationXML delegate behavior only; not full package import, archive lookup, Apple App/Files, viewport, or native cold reopen. No compiler execution claimed in this commit.
