import Foundation

// Actual random isolated UserDefaults domain only. No user preference store,
// real root/window ownership, App or native rendering.
@main
struct BundledRecordFixtureAuthorityChecks {
    typealias W = BundledRecordFixtureAuthority
    @MainActor
    static func main() throws {
        let suite = "duo.isolated.bundled-authority." + UUID().uuidString
        guard let witness = UserDefaults(suiteName: suite),
              let authority = W(fixtureSuiteName: suite),
              let foreign = W(fixtureSuiteName: suite) else { preconditionFailure("isolated suite") }
        defer { witness.removePersistentDomain(forName: suite) }
        precondition(W(fixtureSuiteName: "not-a-fixture-domain") == nil)

        let key = "reader.sample.mist", id = UUID(), reader = UUID()
        let prefix = #" { "bookmarks":[2,0], "annotations":{"1":{"text":"new \"page\":0","important":true,"quote":"e\u0301","evidenceTerms":[]}}, "pa\u0067e" : "#
        let ending = #" , "flowPosition":"AQI=", "flowPoints":24, "continuous":false "#
        let tail = "} "
        let initial = Data((prefix + "0" + ending + tail).utf8)
        let pageOne = Data((prefix + "1" + ending + tail).utf8)
        let visited = Data((prefix + "1" + ending + #","visited":[0,1]"# + tail).utf8)
        witness.set(initial, forKey: key)
        func raw(_ key: String) -> Data? {
            witness.persistentDomain(forName: suite)?[key] as? Data
        }
        func edition(_ text: LibraryText = .harbor) -> BundledLibrarySourceAdmission.Edition {
            .init(key: key, editionID: id, title: "雾港来信", author: "林晚舟",
                  text: text, isOwned: false, isPreparedImport: false)
        }
        func open(_ result: Result<W.Opening, W.Rejection>) -> W.Opening {
            guard case .success(let x) = result else { preconditionFailure("lease") }
            return x
        }
        func refused(_ result: Result<W.Opening, W.Rejection>, _ reason: W.Rejection) {
            guard case .failure(let x) = result, x == reason else { preconditionFailure("wrong lease refusal") }
        }
        func window(_ result: Result<W.WindowTicket, W.Rejection>) -> W.WindowTicket {
            guard case .success(let t) = result else { preconditionFailure("window") }
            return t
        }
        func committed(_ result: W.Outcome) -> W.Snapshot {
            guard case .committed(let x) = result else { preconditionFailure("not committed") }
            return x
        }
        let opening = open(authority.acquire(edition(), owner: reader, route: .reader))
        precondition(opening.snapshot.record.page == 0 && raw(key) == initial)
        refused(authority.acquire(edition(), owner: UUID(), route: .reader), .occupied)
        refused(authority.acquire(edition(), owner: UUID(), route: .library), .occupied)
        var modified = LibraryText.harbor.pages
        modified[0] += "异"
        refused(authority.acquire(edition(LibraryText(subjects: LibraryText.harbor.subjects, pages: modified)),
                                  owner: reader, route: .reader), .invalidSource)
        let riverKey = "reader.sample.river"
        let riverRaw = Data(#"{"page":0,"bookmarks":[]}"#.utf8)
        witness.set(riverRaw, forKey: riverKey)
        let river = BundledLibrarySourceAdmission.Edition(key: riverKey, editionID: UUID(),
            title: "长河落日", author: "沈砚秋", text: .river, isOwned: false, isPreparedImport: false)
        let riverOpening = open(authority.acquire(river, owner: UUID(), route: .reader))
        precondition(riverOpening.snapshot.record.page == 0 && raw(riverKey) == riverRaw && raw(key) == initial)
        authority.retire(riverOpening.lease)
        precondition(foreign.selectFixedPage(opening.lease, expected: opening.snapshot.version, target: 1) ==
                     .rejected(.notCurrent))
        let windowZero = window(authority.designateWindow(opening.lease, expected: opening.snapshot.version,
                                                           anchor: 0, spread: false))
        let one = committed(authority.selectFixedPage(opening.lease, expected: opening.snapshot.version, target: 1))
        precondition(raw(key) == pageOne && one.record.page == 1 && one.version != opening.snapshot.version)
        precondition(one.record.notes[1]?.quote.utf8.elementsEqual("e\u{0301}".utf8) == true)
        precondition(authority.selectFixedPage(opening.lease, expected: opening.snapshot.version, target: 2) ==
                     .rejected(.staleVersion))
        precondition(authority.visitFixed(opening.lease, expected: one.version, ticket: windowZero) ==
                     .rejected(.invalidWindow))
        precondition(authority.selectFixedPage(opening.lease, expected: one.version, target: 1) == .unchanged(one))
        precondition(raw(key) == pageOne)

        let oldWindow = window(authority.designateWindow(opening.lease, expected: one.version, anchor: 1, spread: false))
        let liveWindow = window(authority.designateWindow(opening.lease, expected: one.version, anchor: 1, spread: true))
        authority.retireWindow(opening.lease, ticket: oldWindow)
        precondition(authority.visitFixed(opening.lease, expected: one.version, ticket: oldWindow) ==
                     .rejected(.invalidWindow))
        let two = committed(authority.visitFixed(opening.lease, expected: one.version, ticket: liveWindow))
        precondition(raw(key) == visited && two.record.seen == [0,1] && two.version != one.version)
        precondition(two.record.notes == one.record.notes && two.record.bookmarks == [0,2])
        let repeatWindow = window(authority.designateWindow(opening.lease, expected: two.version, anchor: 1, spread: true))
        precondition(authority.visitFixed(opening.lease, expected: two.version, ticket: repeatWindow) == .unchanged(two))
        precondition(authority.visitFixed(opening.lease, expected: two.version, ticket: repeatWindow) ==
                     .rejected(.invalidWindow))
        precondition(raw(key) == visited)
        precondition(authority.selectFixedPage(opening.lease, expected: two.version, target: 50) ==
                     .rejected(.invalidIntent))
        precondition(raw(key) == visited)

        // An independent same-suite process-local witness changes bytes.
        // The current lease observes conflict, does not write and retires.
        let external = Data(#"{"page":2,"bookmarks":[],"visited":[2]}"#.utf8)
        witness.set(external, forKey: key)
        precondition(authority.selectFixedPage(opening.lease, expected: two.version, target: 1) ==
                     .rejected(.staleRaw))
        precondition(raw(key) == external)
        precondition(authority.selectFixedPage(opening.lease, expected: two.version, target: 1) ==
                     .rejected(.notCurrent))
        let library = open(authority.acquire(edition(), owner: UUID(), route: .library))
        authority.retire(opening.lease)
        refused(authority.acquire(edition(), owner: UUID(), route: .reader), .occupied)
        precondition(authority.selectFixedPage(library.lease, expected: library.snapshot.version, target: 1) ==
                     .rejected(.wrongRoute))
        authority.retire(library.lease)
        let reopened = open(authority.acquire(edition(), owner: reader, route: .reader))
        precondition(reopened.snapshot.record.page == 2 && raw(key) == external)
        authority.retire(library.lease)
        refused(authority.acquire(edition(), owner: UUID(), route: .reader), .occupied)
        authority.retire(reopened.lease)
        witness.removeObject(forKey: key)
        refused(authority.acquire(edition(), owner: reader, route: .reader), .missingOrMalformed)
        witness.set(Data(#"{"page":0,"bookmarks":[],"page":0}"#.utf8), forKey: key)
        refused(authority.acquire(edition(), owner: reader, route: .reader), .missingOrMalformed)
        witness.set(Data(#"{"page":0,"bookmarks":[],"continuous":true}"#.utf8), forKey: key)
        refused(authority.acquire(edition(), owner: reader, route: .reader), .incompatibleRecord)
        // ReconciliationRequired is an explicit post-write readback failure
        // branch in the actual authority; not forced by this real-domain test.
        print("E02_BUNDLED_FIXTURE_AUTHORITY_READBACK_SOURCE_FIXTURE_OK")
    }
}
