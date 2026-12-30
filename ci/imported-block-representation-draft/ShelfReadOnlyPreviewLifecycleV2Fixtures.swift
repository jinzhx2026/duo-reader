import Foundation

@main
struct ShelfReadOnlyPreviewLifecycleFixtures {
    @MainActor
    static func main() {
        typealias M = ShelfReadOnlyPreviewLifecycle
        let root = UUID(), sheet = UUID(), owner = UUID(), membership = UUID()
        let source = M.Source(key: "owned.fixture", digest: "fixture", revision: "import-1:fixture", fileIdentity: "file")
        let wrong = M.Source(key: source.key, digest: source.digest, revision: "other", fileIdentity: source.fileIdentity)
        func facts(rootEpoch: UUID? = nil, shelf: UUID? = nil, ownership: UUID? = nil,
                   membershipEpoch: UUID? = nil, idle: Bool = true,
                   presented: Bool = true, navigation: Bool = true,
                   competing: Bool = true, noOwners: Bool = true,
                   exact: M.Source? = nil, hasExact: Bool = true) -> M.Facts {
            M.Facts(rootEpoch: rootEpoch ?? root, shelfSession: shelf ?? sheet, ownershipEpoch: ownership ?? owner,
                    membershipEpoch: membershipEpoch ?? membership, rootIdle: idle, shelfPresented: presented,
                    noPendingNavigation: navigation, noCompetingPresentation: competing,
                    noReadingOwners: noOwners, exactManagedSource: hasExact ? (exact ?? source) : nil)
        }
        let old = ["甲", "e\u{0301}"]
        let rows = [M.Row(text: old[0], legacyIndex: 0), M.Row(text: "👩‍💻", legacyIndex: nil),
                    M.Row(text: old[1], legacyIndex: 1)]
        func display(source other: M.Source? = nil, paired: [String]? = nil, rows mapped: [M.Row]? = nil) -> M.Display? {
            M.Display.validate(legacySource: source, legacyRows: old, legacyHeadings: [:],
                pairedSource: other ?? source, pairedRows: paired ?? old, pairedHeadings: [:], rows: mapped ?? rows)
        }
        let d = display()!
        precondition(d.text == ["甲", "👩‍💻", "e\u{0301}"])
        precondition(display(source: wrong) == nil)
        precondition(display(paired: ["甲", "\u{00e9}"]) == nil)
        precondition(display(rows: [rows[0], rows[1]]) == nil)
        precondition(display(rows: [rows[2], rows[0]]) == nil)
        precondition(display(rows: [rows[0], rows[0], rows[2]]) == nil)
        precondition(display(rows: [rows[0], M.Row(text: "— ", legacyIndex: nil), rows[2]]) == nil)
        precondition(display(rows: [rows[0], M.Row(text: " ", legacyIndex: nil), rows[2]]) == nil)
        precondition(display(rows: [rows[0], M.Row(text: "A", legacyIndex: nil), rows[2]]) == nil)
        precondition(display(rows: [rows[0], M.Row(text: String(repeating: "—", count: 351), legacyIndex: nil), rows[2]]) == nil)
        let empty = M.Source(key: "", digest: "fixture", revision: "import-1:fixture", fileIdentity: "file")
        precondition(M.Display.validate(legacySource: empty, legacyRows: old, legacyHeadings: [:],
            pairedSource: empty, pairedRows: old, pairedHeadings: [:], rows: rows) == nil)
        let model = M()
        precondition(model.begin(source: empty, facts: facts(exact: empty)) == nil)
        for invalid in [facts(idle: false), facts(presented: false), facts(navigation: false),
                        facts(competing: false), facts(noOwners: false), facts(hasExact: false)] {
            precondition(model.begin(source: source, facts: invalid) == nil)
        }
        let canceled = model.begin(source: source, facts: facts())!
        precondition(model.begin(source: source, facts: facts()) == nil)
        model.dismiss(canceled)
        let fresh = model.begin(source: source, facts: facts())!
        precondition(!model.complete(canceled, display: d, facts: facts()))
        model.dismiss(canceled)
        precondition(model.complete(fresh, display: d, facts: facts()))
        precondition(model.currentDisplay(facts: facts()) == d.text)
        precondition(!model.complete(fresh, display: d, facts: facts()))
        for invalid in [facts(rootEpoch: UUID()), facts(shelf: UUID()), facts(ownership: UUID()),
                        facts(membershipEpoch: UUID()), facts(exact: wrong), facts(navigation: false),
                        facts(noOwners: false)] {
            // A mismatched mount read irreversibly retires this request.
            precondition(model.currentDisplay(facts: invalid) == nil)
            precondition(model.currentDisplay(facts: facts()) == nil)
            let replacement = model.begin(source: source, facts: facts())!
            precondition(model.complete(replacement, display: d, facts: facts()))
        }
        model.observeCurrent(facts(ownership: UUID()))
        precondition(model.currentDisplay(facts: facts()) == nil)
        let expired = model.begin(source: source, facts: facts())!
        precondition(!model.complete(expired, display: d, facts: facts(shelf: UUID())))
        let failed = model.begin(source: source, facts: facts())!
        precondition(!model.complete(failed, display: nil, facts: facts()))
        let last = model.begin(source: source, facts: facts())!
        precondition(model.complete(last, display: d, facts: facts()))
        let sameReference = model
        sameReference.dismiss(last)
        precondition(model.currentDisplay(facts: facts()) == nil) // reference copies cannot fork authority
        print("SHELF_READONLY_PREVIEW_LIFECYCLE_SOURCE_FIXTURE_OK")
    }
}
