import Foundation

@main struct ExactAuthorizationHostCheck {
    static func main() {
        func locator(_ auth: SyntheticAuthorizationStatus, shop: String? = "USA", fix: String? = "US",
                     online: Bool = true, generation: Int = 7, session: Int = 3) -> SyntheticLocator {
            SyntheticLocator(manager: SyntheticManager(authorizationStatus: auth), country: fix,
                checking: false, shop: shop, online: online, shopReady: true,
                generation: generation, session: session, testingChanges: false)
        }
        func scope(_ observed: SyntheticLocator, _ system: String? = "US") -> CatalogScope {
            SyntheticSourceLibrary(locator: observed, phase: .active, fallbackRegion: system).observedScope
        }
        let authorized = locator(.authorizedWhenInUse)
        let permit = authorized.downloadPermit(system: "US")!
        precondition(scope(authorized) == .us)
        precondition(authorized.downloadEligibility(permit, system: "US") == .allowed)
        let denied = locator(.denied)
        let restricted = locator(.restricted)
        #if D06_CANDIDATE
        for observation in [denied, restricted, locator(.notDetermined), locator(.unknown)] {
            precondition(scope(observation) == .local)
            precondition(observation.downloadPermit(system: "US") == nil)
            precondition(observation.downloadEligibility(permit, system: "US") == .sourceChanged)
        }
        precondition(locator(.denied, session: 4).downloadEligibility(permit, system: "US") == .sessionEnded)
        let shops: [String?] = [nil, "USA", "CHN", "JPN"]
        let fixes: [String?] = [nil, "US", "CN", "JP", "ZZ"]
        let systems: [String?] = [nil, "US", "CN", "JP"]
        for shop in shops {
            for fix in fixes {
                for system in systems {
                    for online in [true, false] {
                        for status in [SyntheticAuthorizationStatus.authorizedWhenInUse, .authorizedAlways] {
                            let actual = locator(status, shop: shop, fix: fix, online: online)
                            let expected = SourcePolicy.scope(shop: shop, fix: fix, system: system, online: online)
                            precondition(scope(actual, system) == expected)
                            precondition(actual.downloadPermit(system: system)?.scope == SourceDownloadPermit.issue(session: 3, generation: 7, scope: expected)?.scope)
                        }
                        for status in [SyntheticAuthorizationStatus.denied, .restricted, .notDetermined, .unknown] {
                            let actual = locator(status, shop: shop, fix: fix, online: online)
                            let expected = SourcePolicy.scope(shop: shop, fix: nil, system: system, online: online)
                            precondition(scope(actual, system) == expected)
                            precondition(expected == .local || expected == .mainland)
                            precondition(actual.downloadPermit(system: system) == nil)
                        }
                    }
                }
            }
        }
        precondition(SyntheticSourceLibrary(locator: authorized, phase: .inactive, fallbackRegion: "US").observedScope == .local)
        // The exact source conditional body is evaluated in a separate
        // synthetic helper only. This is not targetEnvironment(simulator).
        let explicit = SyntheticExplicitInjectionProjection(country: "US", testingChanges: true, authorized: false)
        let passive = SyntheticExplicitInjectionProjection(country: "US", testingChanges: false, authorized: false)
        precondition(explicit.authorizedSourceCountry == "US")
        if ProcessInfo.processInfo.arguments.contains("-regionProof") {
            precondition(passive.authorizedSourceCountry == "US")
            print("D06_EXTRACTED_EXPLICIT_REGION_INJECTION_BRANCH_MODEL_OK")
        } else {
            precondition(ProcessInfo.processInfo.arguments.contains("-d06PermissionAudit"))
            precondition(passive.authorizedSourceCountry == nil)
            print("D06_EXTRACTED_CURRENT_AUTHORIZATION_SCOPE_GUARD_OK")
        }
        #else
        precondition(scope(denied) == .us && scope(restricted) == .us)
        precondition(denied.downloadPermit(system: "US")?.scope == .us)
        precondition(restricted.downloadPermit(system: "US")?.scope == .us)
        precondition(denied.downloadEligibility(permit, system: "US") == .allowed)
        precondition(restricted.downloadEligibility(permit, system: "US") == .allowed)
        print("D06_EXTRACTED_LEGACY_STALE_AUTHORIZATION_ALLOWED_OBSERVED")
        #endif
    }
}
