import Foundation

@main
struct RegionPolicyChecks {
    final class Sender {}
    static func main() {
        // Existing scope policy remains exact and does not claim availability/rights.
        let rows: [(String?,String?,String?,CatalogScope)] = [
            ("USA","CN","US",.mainland), ("CHN","US","US",.mainland),
            ("USA","US","CN",.us), ("JPN","JP","US",.general),
            ("USA","DE","US",.general), ("FRA","US","US",.general),
            (nil,"CN","US",.mainland), (nil,"US","US",.general),
            ("USA",nil,"CN",.mainland), ("USA",nil,"US",.local),
            (nil,nil,nil,.local), (nil,"ZZ","001",.local),
            ("CHN",nil,nil,.mainland), ("USA"," cn ","US",.mainland)
        ]
        for (shop,fix,system,expected) in rows {
            precondition(SourcePolicy.scope(shop:shop,fix:fix,system:system,online:true) == expected)
            precondition(SourcePolicy.scope(shop:shop,fix:fix,system:system,online:false) == .local)
        }
        precondition(SourcePolicy.language(.automatic,preferences:["ja","en-US"],country:"US") == .english)
        precondition(SourcePolicy.language(.english,preferences:["zh"],country:"CN") == .english)
        precondition(SourcePolicy.language(.automatic,preferences:["zh-Hans"],country:"JP") == .chinese)
        precondition(SourcePolicy.language(.automatic,preferences:["ja"],country:"CN") == .chinese)
        precondition(SourcePolicy.language(.automatic,preferences:["ja"],country:"US") == .all)
        // Authorization observer and superseded request cannot impersonate a
        // later active request even when a callback timestamp would be fresh.
        let observer=Sender(), old=Sender(), current=Sender()
        for enabled in [false,true] {
            for checking in [false,true] {
                for active in [nil,old,current] as [Sender?] {
                    for callback in [observer,old,current] {
                        precondition(SourcePolicy.acceptsLocationCallback(active:active,callback:callback,enabled:enabled,checking:checking) == (enabled && checking && active === callback))
                    }
                }
            }
        }
        precondition(!SourcePolicy.acceptsLocationCallback(active:current,callback:old,enabled:true,checking:true))
        precondition(!SourcePolicy.acceptsLocationCallback(active:current,callback:observer,enabled:true,checking:true))
        precondition(SourcePolicy.acceptsLocationCallback(active:current,callback:current,enabled:true,checking:true))
        precondition(!SourcePolicy.acceptsLocationCallback(active:nil,callback:current,enabled:false,checking:false))
        print("D06_POLICY_IDENTITY_CHECKS_OK")
    }
}
