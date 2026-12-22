import Foundation

/// Keep the reader’s own words separate from the exact source sentence.
/// The subject is the selected star, not every term elsewhere on the page.
struct ReadingAnnotation: Codable, Equatable {
    var text: String
    let important: Bool
    let quote: String
    let subject: String?
    // Retain only terms attested by the quote when the rolling excerpt expires.
    var evidenceTerms: [String]? = nil
    // Optional for backward compatibility. Only set at a verified capture.
    fileprivate(set) var capturedRevision: String? = nil
}

/// Sample books currently have fixed page breaks. Keep the selected page and
/// bookmarks separate from the first page of a spread.
struct ReadingRecord: Codable, Equatable {
    // Keep the original page namespace for notes, atlas and bookmarks.
    // Missing keys decode as nil for records saved before continuous layout.
    var continuous: Bool?
    var flowPosition: Data?
    var flowPoints: Int?
    var paragraphCount: Int?
    struct Extract: Codable, Equatable {
        let index: Int
        let text: String
        let terms: [String]
        var capturedRevision: String? = nil
        // Only a committed import dwell can issue this. Missing on legacy and note-only captures.
        var dwellRevision: String? = nil
    }
    private(set) var extracts: [Extract]?

    mutating func remember(_ index: Int, text: String, terms: [String],
                           verifiedRevision: String? = nil, afterDwell: Bool = false) {
        guard index >= 0, index < (paragraphCount ?? 0), !text.isEmpty else { return }
        let prior = extracts?.first { $0.index == index }
        let retained = prior?.capturedRevision == verifiedRevision &&
            prior?.dwellRevision == verifiedRevision && prior?.text.utf8.elementsEqual(text.utf8) == true
        let dwell = text.count <= 240 && (afterDwell || retained) ? verifiedRevision : nil
        var recent = (extracts ?? []).filter { $0.index != index }
        recent.append(Extract(index: index, text: String(text.prefix(240)), terms: Array(terms.prefix(6)),
                              capturedRevision: verifiedRevision, dwellRevision: dwell))
        extracts = Array(recent.suffix(32))
    }
    private var savedPassages: [PassageLocation]?
    var passageBookmarks: [PassageLocation] { savedPassages ?? [] }

    mutating func addPassage(_ mark: PassageLocation) {
        guard !passageBookmarks.contains(mark) else { return }
        savedPassages = [mark] + passageBookmarks
    }

    mutating func removePassage(_ mark: PassageLocation) {
        let kept = passageBookmarks.filter { $0 != mark }
        savedPassages = kept.isEmpty ? nil : kept
    }

    var page = 0
    var bookmarks: Set<Int> = []

    private var visited: Set<Int>?
    private var annotations: [Int: ReadingAnnotation]?
    var seen: Set<Int> { visited ?? [] }
    var importantNotes: Set<Int> { Set(notes.compactMap { $0.value.important ? $0.key : nil }) }
    var notes: [Int: ReadingAnnotation] { annotations ?? [:] }

    enum ShelfMark: Int { case unopened, visited, annotated, starred }

    struct ShelfBookmark: Equatable {
        let mark: ShelfMark
        // Fraction of usable travel from the centre towards the front (+X).
        let position: Float
        static let unopened = ShelfBookmark(mark: .unopened, position: 0)
    }

    func shelfBookmark(count: Int) -> ShelfBookmark {
        let mark = shelfMark
        guard count > 0, mark != .unopened else { return .unopened }
        let index = min(max(0, page), count - 1)
        let fraction = count == 1 ? 0.5 : Float(index) / Float(count - 1)
        return ShelfBookmark(mark: mark, position: 1 - 2 * fraction)
    }

    var shelfMark: ShelfMark {
        if !importantNotes.isEmpty { return .starred }
        if !notes.isEmpty { return .annotated }
        if !seen.isEmpty || !bookmarks.isEmpty || !passageBookmarks.isEmpty { return .visited }
        return .unopened
    }

    init(page: Int = 0) { self.page = page }

    mutating func visit(_ window: ReadingWindow) {
        var pages = seen
        for p in window.base..<(window.base + window.step) where p < window.count { pages.insert(p) }
        if pages != seen { visited = pages }
    }

    // Only committed reader leaves count. A Core Text page can straddle
    // several original pages, or begin with the preceding page's separator.
    mutating func visitPrinted(_ leaves: [NSRange], in body: ContinuousText) {
        var pages = seen
        for leaf in leaves {
            guard leaf.length > 0, Range(leaf, in: body.text) != nil,
                  let first = body.sourcePage(at: leaf.location),
                  let last = body.sourcePage(at: NSMaxRange(leaf) - 1) else { continue }
            for index in first...last where !pages.contains(index) {
                let lower = max(leaf.location, body.starts[index])
                let upper = index < last ? body.starts[index + 1] : NSMaxRange(leaf)
                if body.firstPrintedOffset(in: NSRange(location: lower, length: upper - lower)) != nil {
                    pages.insert(index)
                }
            }
        }
        if pages != seen { visited = pages }
    }

    mutating func annotate(_ page: Int, _ annotation: ReadingAnnotation, verifiedRevision: String? = nil) {
        var values = notes
        var value = annotation
        // Never carry a caller-supplied annotation's provenance into a new write.
        // An edit without verification may preserve provenance only for the exact old quote.
        let old = values[page]
        value.capturedRevision = verifiedRevision ?? old.flatMap {
            $0.quote.utf8.elementsEqual(value.quote.utf8) ? $0.capturedRevision : nil
        }
        value.text = String(annotation.text.trimmingCharacters(in: .whitespacesAndNewlines).prefix(800))
        if paragraphCount != nil {
            let current = extracts?.first(where: { $0.index == page })?.terms ?? []
            let previous = values[page]?.evidenceTerms ?? []
            var terms = [String]()
            for term in current + previous where !term.isEmpty && value.quote.contains(term) && !terms.contains(term) {
                terms.append(term)
                if terms.count == 6 { break }
            }
            value.evidenceTerms = terms.isEmpty ? nil : terms
        }
        values[page] = value.text.isEmpty && !value.important ? nil : value
        annotations = values.isEmpty ? nil : values
    }

    mutating func toggleBookmark() {
        if !bookmarks.insert(page).inserted { bookmarks.remove(page) }
    }

    static func load(key: String, count: Int, store: UserDefaults) -> Self {
        guard let data = store.data(forKey: key),
              var record = try? JSONDecoder().decode(Self.self, from: data)
        else { return Self() }
        record.extracts = record.extracts?.filter { $0.index >= 0 && $0.index < count }
        record.page = min(max(0, record.page), max(0, count - 1))
        record.bookmarks = record.bookmarks.filter { $0 >= 0 && $0 < count }
        record.visited = record.visited?.filter { $0 >= 0 && $0 < count }
        record.annotations = record.annotations?.filter { $0.key >= 0 && $0.key < count }
        return record
    }

    func save(key: String, store: UserDefaults) {
        if let data = try? JSONEncoder().encode(self) { store.set(data, forKey: key) }
    }
}

// Foundation can bridge a UTF-16 range that splits a combining sequence.
// The stored quote and its context must both start and end on Characters.
private func passageRange(_ selection: NSRange, in text: String) -> Range<String.Index>? {
    guard let range = Range(selection, in: text),
          (range.lowerBound == text.endIndex || text.indices.contains(where: { $0 == range.lowerBound })),
          (range.upperBound == text.endIndex || range.upperBound == range.lowerBound || text.indices.contains(where: { $0 == range.upperBound })) else { return nil }
    return range
}

/// Offsets use Core Text's UTF-16 units. A changed revision must match a
/// unique passage with context before a saved note can be moved.
struct PassageLocation: Codable, Hashable {
    let edition: String
    let chapter: String
    let revision: String
    let offset: Int
    let quote: String
    let before: String
    let after: String

    init?(edition: String, chapter: String, revision: String, text: String, selection: NSRange) {
        guard selection.length > 0, let range = passageRange(selection, in: text) else { return nil }
        self.edition = edition
        self.chapter = chapter
        self.revision = revision
        offset = selection.location
        quote = String(text[range])
        before = String(text[..<range.lowerBound].suffix(16))
        after = String(text[range.upperBound...].prefix(16))
    }

    func resolve(edition: String, chapter: String, revision: String, text: String) -> NSRange? {
        guard self.edition == edition, self.chapter == chapter, !quote.isEmpty else { return nil }
        let needle = before + quote + after
        let span = needle.utf16.count
        let prefix = before.utf16.count
        func selection(_ start: Int) -> NSRange? {
            let result = NSRange(location: start + prefix, length: quote.utf16.count)
            return passageRange(result, in: text) == nil ? nil : result
        }
        if revision == self.revision, offset >= prefix, offset - prefix <= text.utf16.count - span,
           let match = Range(NSRange(location: offset - prefix, length: span), in: text),
           text[match].utf16.elementsEqual(needle.utf16) {
            return selection(offset - prefix)
        }
        guard let first = text.range(of: needle, options: .literal),
              text.range(of: needle, options: [.literal, .backwards]) == first else { return nil }
        return selection(first.lowerBound.utf16Offset(in: text))
    }
}

/// The two paragraph breaks belong to the preceding source page. All offsets
/// are UTF-16 offsets, matching the Core Text ranges consumed by the reader.
struct ContinuousText {
    let text: String
    let starts: [Int]

    init(_ pages: [String]) {
        var offsets: [Int] = []
        var total = 0
        for page in pages {
            offsets.append(total)
            total += page.utf16.count + 2
        }
        starts = offsets
        text = pages.joined(separator: "\n\n")
    }

    func sourcePage(at offset: Int) -> Int? {
        guard offset >= 0, offset < text.utf16.count else { return nil }
        return starts.lastIndex(where: { $0 <= offset })
    }

    /// A page can start on the separator between two original leaves.
    /// Never move forward across the current rendered page when skipping it.
    func firstPrintedOffset(in leaf: NSRange) -> Int? {
        guard let range = Range(leaf, in: text),
              let start = text[range].firstIndex(where: { !$0.isWhitespace }) else { return nil }
        return start.utf16Offset(in: text)
    }

    func mark(at offset: Int, edition: String) -> PassageLocation? {
        guard sourcePage(at: offset) != nil,
              let start = passageRange(NSRange(location: offset, length: 0), in: text)?.lowerBound else { return nil }
        let length = text[start...].prefix(24).utf16.count
        return PassageLocation(edition: edition, chapter: "continuous", revision: "1",
                               text: text, selection: NSRange(location: offset, length: length))
    }

    func locate(_ mark: PassageLocation, edition: String) -> Int? {
        mark.resolve(edition: edition, chapter: "continuous", revision: "1", text: text)?.location
    }

    @discardableResult
    func resume(at offset: Int, edition: String, into record: inout ReadingRecord) -> Bool {
        guard let original = sourcePage(at: offset), let mark = mark(at: offset, edition: edition),
              let data = try? JSONEncoder().encode(mark) else { return false }
        record.page = original
        record.flowPosition = data
        return true
    }
}
