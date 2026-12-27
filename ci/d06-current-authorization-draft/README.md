# D06 current authorization projection, source-only

Exact previously compiled final30 SourcePolicy.swift e981c99667f4945fb9ddca412e7e9672f5bae62579072ee56ec86f4fa640a3ae (actual final30 activation f3452710e0748055f2738935a79a9ad3752800af, actual combined36 78e94919ff2500b96f36e271248faf99b0763621). Exact same preimage in independent dormant42 map. The patch touches only SourcePolicy.swift, post f7d0598062cb8e100f6cf493355d91496e4b8308bc835162abe41a39fbfc522d; same36 successor map 99c0846d6b88acbfb9c1e5d94196157d1a04bdcf7a3281912cea81cc10f61112; dormant42 overlap-compatible map 1fb2f30ab412231f0290b4d0b441b092402a97d63f41337669ae78f23296f0cb.

Concrete source-state admission gap, not an observed OS race: after accepted US fix on USA storefront, if current CLLocationManager.authorizationStatus becomes denied/restricted before its async change callback clears country/checking/generation, old downloadScope and SourceLibrary.scope still consume cached country. In that interval an existing permit can remain allowed and a new one can be issued. Existing callback sender/generation and late session gates don't read actual authorization at scope/admission time.

New computed authorizedSourceCountry projects only a currently authorized fix into the two source scope computations, including all existing permit issue/retry/postfetch rechecks. Denied/restricted/notDetermined/unknown ignore cached fix and use the unchanged no-fix scope matrix (local, or existing mainland restriction when applicable). Existing permission prompt, refresh, StoreKit/path monitoring, rights text, language setting and language fallback, caller source identity, store/import/transfer/cancellation, exact session/permit mechanics unchanged. Explicit simulator -sourceChanges/-regionProof policy injections remain intentionally unchanged; real OS -d06PermissionAudit has no bypass. No source scope widening, no permission grant or request, no product/formal changes here. A rapid deny→regrant before any observed callback and actual SwiftUI rendering/event delivery remain outside this narrow check.

Offline exact tracked five-patch reconstruction, exact pre/post map, inverse patch, scope/callback preservation, synthetic predelegate state counterexample and bad patch rejection:

    python3 -B ci/d06-current-authorization-draft/test_source.py "$PWD" -q

Optional future actual Apple Swift pure regression, not native OS evidence:

    python3 -B ci/d06-current-authorization-draft/test_source.py "$PWD" --extract "$PRIVATE/fresh-d06"
    xcrun --sdk macosx swiftc -swift-version 5 -parse-as-library "$PRIVATE/fresh-d06/RegionRules.swift" ci/d06-current-authorization-draft/AuthorizationProjectionChecks.swift -o "$PRIVATE/d06-authorization"
    "$PRIVATE/d06-authorization"

Exact extracted rules SHA e5b20bdeedf149f179cc914823b9e82bbb342a69a10134c731cd79374f676ebb. Pure fixture tests stale cached US denial with unchanged session/generation, revoked permit, no new permit, source scope matrix preserving authorized rows and no unauthorized general/US. Existing actual source host result and native denial route stay old baseline; no native test claims. Actual real-time authorization callback order requires separate native evidence; no automatic activation.
