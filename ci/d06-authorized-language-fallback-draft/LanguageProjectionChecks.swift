import Foundation

/// Actual unchanged SourcePolicy pure rules + the old/new presentation
/// projection. Boolean authorization is synthetic, never actual CoreLocation.
@main struct LanguageProjectionChecks {
    static func displayed(_ preference: CatalogLanguage, _ preferences: [String],
                          _ scope: CatalogScope, _ cached: String?, _ locale: String?,
                          _ authorized: Bool, _ corrected: Bool) -> CatalogLanguage {
        if scope == .mainland && preference == .automatic { return .chinese }
        let fix = corrected ? SourcePolicy.currentAuthorizedFix(cached, authorized: authorized) : cached
        return SourcePolicy.language(preference, preferences: preferences,
                                     country: fix ?? SourcePolicy.valid(locale))
    }
    static func main() {
        let local = SourcePolicy.scope(shop: "USA", fix: SourcePolicy.currentAuthorizedFix("CN", authorized: false), system: "JP", online: true)
        precondition(local == .local)
        precondition(displayed(.automatic, ["ja"], local, "CN", "JP", false, false) == .chinese)
        precondition(displayed(.automatic, ["ja"], local, "CN", "JP", false, true) == .all)
        let offline = SourcePolicy.scope(shop: "USA", fix: nil, system: "CN", online: false)
        precondition(offline == .local)
        precondition(displayed(.automatic, ["ja"], offline, "JP", "CN", false, false) == .all)
        precondition(displayed(.automatic, ["ja"], offline, "JP", "CN", false, true) == .chinese)
        for scope in [CatalogScope.local, .mainland, .general, .us] {
            for pref in CatalogLanguage.allCases {
                for langs in [["en-US"], ["zh-Hans"], ["ja", "en-US"], ["ja", "zh-Hans"]] {
                    for authorized in [true, false] {
                        precondition(displayed(pref, langs, scope, "CN", "JP", authorized, false) ==
                                     displayed(pref, langs, scope, "CN", "JP", authorized, true))
                    }
                }
            }
        }
        let fixes: [String?] = [nil, "CN", "US", "JP"]
        let locales: [String?] = [nil, "CN", "JP"]
        for fix in fixes {
            for locale in locales {
                precondition(displayed(.automatic, ["ja"], .local, fix, locale, true, false) ==
                             displayed(.automatic, ["ja"], .local, fix, locale, true, true))
                precondition(displayed(.automatic, ["ja"], .local, fix, locale, false, true) ==
                             displayed(.automatic, ["ja"], .local, nil, locale, false, false))
            }
        }
        print("D06_CURRENT_AUTHORIZATION_LANGUAGE_PRESENTATION_OK")
    }
}
