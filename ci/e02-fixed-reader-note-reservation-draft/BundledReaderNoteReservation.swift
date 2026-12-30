import Foundation

/// Dormant fixed printed-reader reservation. A real root/reader must issue
/// renderer and gesture tokens synchronously from the actual mounted path.
/// This class cannot identify a genuine renderer, prove a visible tap, commit
/// bytes, or establish inter-owner atomicity.
@MainActor final class BundledReaderNoteReservation {
    struct Route {
        let owner: UUID
        let session: UUID
        let edition: UUID
        let key: String
        let pages: [String]
        let subjects: [String]
        let page: Int
        let compact: Bool
        let rendererGeneration: UUID
    }
    struct Renderer: Equatable {
        fileprivate let instance: UUID
        fileprivate let nonce: UUID
    }
    struct Action: Equatable {
        fileprivate let renderer: Renderer
        fileprivate let nonce: UUID
    }
    struct Ticket: Equatable {
        fileprivate let action: Action
        fileprivate let nonce: UUID
    }
    struct Opening {
        let ticket: Ticket
        let quote: String
        let initial: ReadingAnnotation?
    }
    enum Intent {
        case save(text: String, important: Bool, retainedQuote: String)
        case delete(retainedQuote: String)
    }
    enum Rejection: Error, Equatable {
        case retired, wrongRoute, stale, literal, record, note, intent
    }
    enum Outcome: Equatable {
        case unchanged
        case rejected(Rejection)
        case proposal(Data)
    }
    private struct Registered {
        let route: Route
        let renderer: Renderer
        let canonical: LibraryText
    }
    private struct Designated {
        let action: Action
        let block: String
    }
    private struct Active {
        let ticket: Ticket
        let data: Data
        let quote: String
        let initial: ReadingAnnotation?
    }
    private let owner: UUID
    private let session: UUID
    private let instance = UUID()
    private var registered: Registered?
    private var designated: Designated?
    private var active: Active?
    private var retired = false

    init(owner: UUID, session: UUID) { self.owner = owner; self.session = session }

    private func exact(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    private func arrays(_ a: [String], _ b: [String]) -> Bool {
        a.count == b.count && zip(a,b).allSatisfy { exact($0.0,$0.1) }
    }
    private func canonical(_ key: String) -> LibraryText? {
        switch Data(key.utf8) {
        case Data("reader.sample.mist".utf8): return .harbor
        case Data("reader.sample.river".utf8): return .river
        case Data("reader.sample.night".utf8): return .night
        case Data("reader.sample.hills".utf8): return .maps
        default: return nil
        }
    }
    private func sameRoute(_ a: Route, _ b: Route) -> Bool {
        a.owner == owner && a.owner == b.owner && a.session == session && a.session == b.session &&
        a.edition == b.edition && a.rendererGeneration == b.rendererGeneration &&
        a.page == b.page && a.compact == b.compact && exact(a.key,b.key) &&
        arrays(a.pages,b.pages) && arrays(a.subjects,b.subjects)
    }
    // Exact source range, including both Character boundaries, never a normalized or second match.
    private func uniqueLiteral(_ quote: String, in page: String) -> Bool {
        guard !quote.isEmpty else { return false }
        var count = 0
        for start in page.indices where page[start...].utf8.starts(with: quote.utf8) {
            guard let end = page.utf8.index(start, offsetBy: quote.utf8.count, limitedBy: page.utf8.endIndex),
                  end == page.endIndex || page.indices.contains(end),
                  exact(String(page[start..<end]), quote) else { continue }
            count += 1
            if count > 1 { return false }
        }
        return count == 1
    }
    // Stock SpreadReader L480-482/L508: only original printed body blocks, not headings or generated graph lines.
    private func blocks(_ page: String, compact: Bool) -> [String] {
        let text = page.components(separatedBy: "\n\n")
        let heading = text.count > 1 ? text[0] : ""
        let paragraphs = heading.isEmpty ? page : text.dropFirst().joined(separator: compact ? "\n" : "\n\n")
        return paragraphs.components(separatedBy: compact ? "\n" : "\n\n")
    }
    // Only current root registration, never a gesture or delayed callback, may replace renderer authority.
    func registerRenderer(_ route: Route) -> Result<Renderer,Rejection> {
        guard !retired else { return .failure(.retired) }
        guard route.owner == owner, route.session == session,
              let source = canonical(route.key), arrays(route.pages,source.pages),
              arrays(route.subjects,source.subjects), source.pages.indices.contains(route.page)
        else { return .failure(.wrongRoute) }
        if let old = registered, sameRoute(old.route,route) { return .success(old.renderer) }
        let r = Renderer(instance:instance,nonce:UUID())
        registered = Registered(route:route,renderer:r,canonical:source)
        designated = nil; active = nil
        return .success(r)
    }
    func revokeRenderer(_ r: Renderer) {
        guard registered?.renderer == r else { return }
        registered = nil; designated = nil; active = nil
    }
    func retireReader() {
        retired = true; registered = nil; designated = nil; active = nil
    }
    // Synchronous real fixed printed-block gesture only. No toolbar/citation/flow or preview route.
    func designateAction(_ r: Renderer, blockIndex: Int, offered: String) -> Result<Action,Rejection> {
        guard !retired, let live = registered, live.renderer == r, active == nil
        else { return .failure(.stale) }
        let page = live.canonical.pages[live.route.page]
        let printed = blocks(page,compact:live.route.compact)
        guard printed.indices.contains(blockIndex), exact(printed[blockIndex],offered),
              uniqueLiteral(offered,in:page) else { return .failure(.literal) }
        let a = Action(renderer:r,nonce:UUID())
        designated = Designated(action:a,block:offered)
        return .success(a)
    }
    func cancelAction(_ a: Action) {
        if designated?.action == a { designated = nil }
    }
    func begin(_ a: Action, openingData: Data) -> Result<Opening,Rejection> {
        guard !retired, let live = registered, live.renderer == a.renderer,
              let d = designated, d.action == a, active == nil else { return .failure(.stale) }
        designated = nil // one-use on rejection too
        let record: ReadingRecord
        do { record = try StrictReadingRecordJSON.readingRecord(from:openingData) }
        catch { return .failure(.record) }
        let page = live.route.page, n = live.canonical.pages.count
        guard record.paragraphCount == nil, record.continuous != true, record.page == page,
              record.bookmarks.allSatisfy({ (0..<n).contains($0) }),
              record.seen.allSatisfy({ (0..<n).contains($0) }),
              record.notes.keys.allSatisfy({ (0..<n).contains($0) }),
              (record.extracts ?? []).allSatisfy({ (0..<n).contains($0.index) }) else { return .failure(.record) }
        let initial = record.notes[page]
        let quote = initial?.quote ?? d.block
        // A saved quote is preserved even when the clicked body block is longer. Wrong block is rejected.
        guard uniqueLiteral(quote,in:d.block), uniqueLiteral(quote,in:live.canonical.pages[page])
        else { return .failure(.note) }
        let t = Ticket(action:a,nonce:UUID())
        active = Active(ticket:t,data:openingData,quote:quote,initial:initial)
        return .success(Opening(ticket:t,quote:quote,initial:initial))
    }
    func cancel(_ t: Ticket) {
        if active?.ticket == t { active = nil }
    }
    // Current root route must be freshly corroborated; exact same raw snapshot only.
    func submit(_ t: Ticket, currentRoute: Route, currentData: Data, intent: Intent) -> Outcome {
        guard !retired, let a = active, a.ticket == t else { return .rejected(.stale) }
        active = nil
        guard let live = registered, live.renderer == t.action.renderer,
              sameRoute(live.route,currentRoute), a.data == currentData else { return .rejected(.stale) }
        let page = live.route.page, count = live.canonical.pages.count
        let replacement: Data
        do {
            switch intent {
            case let .save(text,important,retainedQuote):
                guard exact(retainedQuote,a.quote) else { return .rejected(.literal) }
                let personal = text.trimmingCharacters(in:.whitespacesAndNewlines)
                guard personal.count <= 800, important || !personal.isEmpty else { return .rejected(.intent) }
                if a.initial != nil {
                    replacement = try StrictReadingRecordJSON.proposeFixedNotePersonalTokens(in:currentData,count:count,
                                                                                               target:page,text:personal,important:important)
                } else {
                    let subject = live.canonical.subjects.first { word in
                        a.quote.indices.contains { a.quote[$0...].utf8.starts(with:word.utf8) }
                    }
                    replacement = try StrictReadingRecordJSON.proposeFixedNoteInsertion(in:currentData,count:count,
                                             target:page,text:personal,important:important,quote:a.quote,subject:subject)
                }
            case let .delete(retainedQuote):
                guard exact(retainedQuote,a.quote), a.initial != nil else { return .rejected(.intent) }
                replacement = try StrictReadingRecordJSON.proposeFixedNoteDeletion(in:currentData,count:count,target:page)
            }
        } catch { return .rejected(.record) }
        return replacement == currentData ? .unchanged : .proposal(replacement)
    }
}
