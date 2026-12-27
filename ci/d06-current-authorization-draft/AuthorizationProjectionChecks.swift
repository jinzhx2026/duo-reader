import Foundation

@main struct AuthorizationProjectionChecks {
    static func main() {
        let old = SourcePolicy.scope(shop: "USA", fix: "US", system: "US", online: true)
        precondition(old == .us)
        let permit = SourceDownloadPermit.issue(session: 3, generation: 7, scope: old)!
        let denied = SourcePolicy.scope(shop: "USA",
            fix: SourcePolicy.currentAuthorizedFix("US", authorized: false),
            system: "US", online: true)
        precondition(denied == .local)
        // Same session/generation models permission changing before the old
        // asynchronous delegate callback; no native authorization claim.
        precondition(permit.eligibility(session: 3, generation: 7, scope: old) == .allowed)
        precondition(permit.eligibility(session: 3, generation: 7, scope: denied) == .sourceChanged)
        precondition(SourceDownloadPermit.issue(session: 3, generation: 7, scope: denied) == nil)
        precondition(permit.eligibility(session: 4, generation: 7, scope: denied) == .sessionEnded)
        let shops: [String?] = [nil, "USA", "CHN", "JPN"]
        let fixes: [String?] = [nil, "US", "CN", "JP", "ZZ"]
        let systems: [String?] = [nil, "US", "CN", "JP"]
        for shop in shops {
            for fix in fixes {
                for system in systems {
                    for online in [true, false] {
                        let unchanged = SourcePolicy.scope(shop: shop, fix: fix, system: system, online: online)
                        let allowed = SourcePolicy.scope(shop: shop,
                            fix: SourcePolicy.currentAuthorizedFix(fix, authorized: true), system: system, online: online)
                        let blocked = SourcePolicy.scope(shop: shop,
                            fix: SourcePolicy.currentAuthorizedFix(fix, authorized: false), system: system, online: online)
                        precondition(allowed == unchanged)
                        precondition(blocked == .local || blocked == .mainland)
                        precondition(blocked == SourcePolicy.scope(shop: shop, fix: nil, system: system, online: online))
                    }
                }
            }
        }
        print("D06_CURRENT_AUTHORIZATION_PROJECTION_CHECKS_OK")
    }
}
