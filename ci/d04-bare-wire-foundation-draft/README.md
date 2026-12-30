# Held stock Foundation bare CollectionIndex wire cross-check

The exact already executed prior Foundation-only donor reuses the source prefix of stock `DuoReader/CollectionStore.swift` 523db497f38d35e92b6376ee8553f51204928efb, before the unique @MainActor CollectionStore declaration (prefix a170912be06d9e5d1dc3c209ee3c03662f8298c5), with the earlier reviewed three UI-only exclusions in `ci/d04-local-first-admission-draft/recipe.json` 8c854b947ab8c341309da3a0a318f39e1aa275e0. Removed only SwiftUI/CryptoKit imports, BookSource's computed CatalogLanguage, and OwnedVolume's computed jacket color/URL. All actual Codable fields, defaults, methods, BookSource URL values and archive/recover are unchanged. Result exact CollectionModel.swift blob 1450adfbb1a3ad29edbfde5216f1830c160ce48f, including inverse reproduction. The frozen source is e2998f361679f2b387f6186517b1aca976314642; the conservative raw lexical comparator is unchanged blob 14908803dcd581e4c9195894ac6f21c4dc0ddd12.

One Swift fixture checks real stock default JSONEncoder/Decoder memory-only output, Unicode combining/ZWJ exact UTF8, optional source URL/omission, removed absent/null/present empty, real archive/recover including deleted group, and unknown root/nested field decode then re-encode (where stock may silently drop unknown fields). Conservative lexical admission must reject those unknown raw inputs and noncanonical legacy filename even if stock decoder accepts them. A Swift re-encode of an unknown raw image is evidence only, never a repair or authorization to overwrite. The Python gate reads the actual 13 synthetic base64-labelled outputs privately with fixed order/size and exact legacy/Unicode/identity observations, and emits just the fixed positive/held count. Actual Swift behavior unknown until execution. Do not loosen lexical checks if the observed representation differs.

Reproduce only on a qualified, previously reviewed immutable Linux Swift compiler with network disabled at compile/run; no App or real user data:

```sh
python3 -I -B ci/d04-bare-wire-foundation-draft/prepare.py prepare "$SOURCE_REPO" "$FRESH_PRIVATE_OUTPUT"
# exact two generated Swift units, language 5 as previous actual donor; no packages.
# In qualified pinned nonroot no-network Swift container with only private output mounted:
swiftc -swift-version 5 CollectionModel.swift BareCollectionWireChecks.swift -o wire-check
./wire-check > private-synthetic-results
# Host Python on exact generated pinned preflight, fixed summary only:
python3 -I -B ci/d04-bare-wire-foundation-draft/prepare.py verify "$FRESH_PRIVATE_OUTPUT" < private-synthetic-results
```
Source pin/forward+inverse reproduced in V8; Python preparation syntax compiled on isolated Dot cloud. Swift compiler not present in that Dot environment; new Swift fixture and complete actual cross-check **NOT RUN**. Prior actual Foundation donor does not pass this new fixture by itself. Expected marker only after actual run: D04_BARE_WIRE_FOUNDATION_LEXICAL_ONLY_OK positive=10 held=3 production=NOT_TESTED. No filesystem/index writing, Darwin, app, authority, schema migration, external CAS, or UI demonstrated.
