import Foundation

/// Dormant continuous original-paragraph reader reservation. A real root/reader must issue
/// renderer and gesture tokens synchronously from the actual mounted path.
/// This class cannot identify a genuine renderer, prove a visible tap, commit
/// bytes, or establish inter-owner atomicity.
@MainActor final class BundledContinuousReaderNoteReservation {
    struct Route {
        let owner: UUID
        let session: UUID
        let edition: UUID
        let key: String
        let pages: [String]
        let subjects: [String]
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
        let target: ContinuousText.AnnotationTarget
        let initial: ReadingAnnotation?
    }
    private struct Active {
        let ticket: Ticket
        let data: Data
        let quote: String
        let initial: ReadingAnnotation?
        let target: ContinuousText.AnnotationTarget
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
        exact(a.key,b.key) &&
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
    // Exact source position must already be admitted, never silently relocated.
    private func coherent(_ raw: Data, _ record: ReadingRecord, source: LibraryText, key: String, offset: Int) -> Bool {
        guard record.paragraphCount == nil, record.continuous == true,
              ContinuousText(source.pages).sourcePage(at:offset) == record.page,
              let result = try? StrictReadingRecordJSON.proposeContinuousPair(in:raw,key:key,pages:source.pages,acceptedOffset:offset)
        else { return false }
        if case .unchanged = result { return true }
        return false
    }
    private func exactNote(_ a: ReadingAnnotation?, _ b: ReadingAnnotation?) -> Bool {
        switch (a,b) {
        case (nil,nil): return true
        case let (x?,y?):
            let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
            guard let left = try? encoder.encode(x), let right = try? encoder.encode(y) else { return false }
            return left == right
        default: return false
        }
    }
    // Only current root registration, never a gesture or delayed callback, may replace renderer authority.
    func registerRenderer(_ route: Route) -> Result<Renderer,Rejection> {
        guard !retired else { return .failure(.retired) }
        guard route.owner == owner, route.session == session,
              let source = canonical(route.key), arrays(route.pages,source.pages),
              arrays(route.subjects,source.subjects)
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
    // Actual gesture supplies original UTF-16 offset and the projected annotationTarget.
    // Caller must later acknowledge actual pair commit before begin, not mint a new action.
    func designateAction(_ r: Renderer, rawAtGesture: Data, offeredOffset: Int,
                         offeredAcceptedOffset: Int, offeredPage: Int, offeredQuote: String) -> Result<Action,Rejection> {
        guard !retired, let live = registered, live.renderer == r, active == nil
        else { return .failure(.stale) }
        // A newer actual gesture retires any previous unbegun action even if it is invalid.
        designated = nil
        guard let record = try? StrictReadingRecordJSON.readingRecord(from:rawAtGesture),
              let priorData = record.flowPosition,
              let prior = try? JSONDecoder().decode(PassageLocation.self,from:priorData),
              coherent(rawAtGesture,record,source:live.canonical,key:live.route.key,offset:prior.offset)
        else { return .failure(.record) }
        var copy = record
        let body = ContinuousText(live.canonical.pages)
        guard let target = body.annotationTarget(at:offeredOffset,edition:live.route.key,into:&copy),
              target.offset == offeredAcceptedOffset, target.page == offeredPage,
              exact(target.quote,offeredQuote), uniqueLiteral(target.quote,in:live.canonical.pages[target.page])
        else { return .failure(.literal) }
        let initial = record.notes[target.page]
        let quote = initial?.quote ?? target.quote
        guard uniqueLiteral(quote,in:target.quote), uniqueLiteral(quote,in:live.canonical.pages[target.page])
        else { return .failure(.note) }
        let action = Action(renderer:r,nonce:UUID())
        designated = Designated(action:action,target:target,initial:initial)
        return .success(action)
    }
    func cancelAction(_ a: Action) {
        if designated?.action == a { designated = nil }
    }
    // Called only after real root's exact page+flow transaction ACK. This proves
    // matching readback content, not that a commit or a real gesture occurred.
    func begin(_ a: Action, acceptedRaw: Data) -> Result<Opening,Rejection> {
        guard !retired, let live = registered, live.renderer == a.renderer,
              let d = designated, d.action == a, active == nil else { return .failure(.stale) }
        designated = nil
        guard let record = try? StrictReadingRecordJSON.readingRecord(from:acceptedRaw),
              record.page == d.target.page,
              coherent(acceptedRaw,record,source:live.canonical,key:live.route.key,offset:d.target.offset)
        else { return .failure(.record) }
        let initial = record.notes[d.target.page]
        guard exactNote(initial,d.initial) else { return .failure(.note) }
        let quote = initial?.quote ?? d.target.quote
        let t = Ticket(action:a,nonce:UUID())
        active = Active(ticket:t,data:acceptedRaw,quote:quote,initial:initial,target:d.target)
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
        guard let record = try? StrictReadingRecordJSON.readingRecord(from:currentData),
              record.page == a.target.page,
              coherent(currentData,record,source:live.canonical,key:live.route.key,offset:a.target.offset)
        else { return .rejected(.record) }
        let page = a.target.page, count = live.canonical.pages.count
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
