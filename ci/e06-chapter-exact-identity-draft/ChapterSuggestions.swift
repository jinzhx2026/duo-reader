import Foundation

/// Read-only local chapter-end extracts. No model, persistence, navigation,
/// cloud access, notes, inferred visits or progress updates.
struct ChapterSuggestions {
    struct Identity: Hashable {
        let edition: String
        let chapter: String
        let revision: String
        var valid: Bool { !edition.isEmpty && !chapter.isEmpty && !revision.isEmpty }

        // Archive path, chapter ID and source revision are original identities,
        // not display labels. Canonically equivalent Swift Strings can name
        // different source bytes, so both equality and hashing use exact UTF-8.
        static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.edition.utf8.elementsEqual(rhs.edition.utf8) &&
            lhs.chapter.utf8.elementsEqual(rhs.chapter.utf8) &&
            lhs.revision.utf8.elementsEqual(rhs.revision.utf8)
        }

        func hash(into hasher: inout Hasher) {
            hasher.combine(Data(edition.utf8))
            hasher.combine(Data(chapter.utf8))
            hasher.combine(Data(revision.utf8))
        }
    }

    struct Entry: Equatable, Identifiable {
        let identity: Identity
        let offset: Int
        let length: Int
        let quote: String
        var id: Int { offset }

        /// This surface does not relocate stale suggestions to a different
        /// revision or first matching quote. Recheck before showing/opening.
        func isCurrent(in text: String, identity current: Identity, shown: IndexSet) -> Bool {
            guard identity == current, current.valid, offset >= 0, length > 0,
                  offset <= text.utf16.count, length <= text.utf16.count - offset,
                  shown.contains(integersIn: offset..<(offset + length)),
                  let range = Range(NSRange(location: offset, length: length), in: text)
            else { return false }
            return text[range].utf8.elementsEqual(quote.utf8)
        }
    }

    /// Conservative complete sentence extraction: Chinese full stops and
    /// question/exclamation marks, including adjacent terminal/closing
    /// punctuation. Do not infer a sentence from a newline or incomplete
    /// trailing fragment. ASCII periods intentionally not guessed (decimal,
    /// abbreviation and initials ambiguity).
    static func entries(identity: Identity, text: String, shown: IndexSet,
                        subjects: [String]) -> [Entry] {
        guard identity.valid, !shown.isEmpty else { return [] }
        let terminals: Set<Character> = ["。", "！", "？", "!", "?"]
        let closers: Set<Character> = ["”", "’", "」", "』", "》", "）", "】", ")", "]", "\"", "'"]
        let terms = Set(subjects.filter { !$0.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty })
        var ranked: [(entry: Entry, score: Int)] = []
        var start = text.startIndex
        var i = start
        while i < text.endIndex {
            let c = text[i]
            if c.isNewline {
                i = text.index(after: i)
                start = i
                continue
            }
            guard terminals.contains(c) else {
                i = text.index(after: i)
                continue
            }
            var end = text.index(after: i)
            while end < text.endIndex, terminals.contains(text[end]) || closers.contains(text[end]) {
                end = text.index(after: end)
            }
            let span = text[start..<end]
            if let begin = span.firstIndex(where: { !$0.isWhitespace }) {
                let exact = String(text[begin..<end])
                let range = NSRange(begin..<end, in: text)
                // Stay within the existing excerpt budget and never truncate.
                // Do not suggest a lone punctuation sequence.
                if exact.count <= 240,
                   text[begin..<i].contains(where: { !$0.isWhitespace && !$0.isPunctuation }),
                   shown.contains(integersIn: range.location..<NSMaxRange(range)) {
                    let entry = Entry(identity: identity, offset: range.location, length: range.length, quote: exact)
                    let score = terms.reduce(0) { $0 + (exact.range(of: $1, options: .literal) == nil ? 0 : 1) }
                    ranked.append((entry, score))
                }
            }
            start = end
            i = end
        }
        let ordered = ranked.sorted {
            if $0.score != $1.score { return $0.score > $1.score }
            return $0.entry.offset < $1.entry.offset
        }
        var used = Set<Data>()
        var result: [Entry] = []
        for row in ordered {
            guard used.insert(Data(row.entry.quote.utf8)).inserted else { continue }
            result.append(row.entry)
            if result.count == 5 { break }
        }
        return result
    }

    enum Trigger: Equatable { case chapterEnd, explicitRequest }

    /// Ephemeral per presentation. The caller supplies an actual end event
    /// only when the final original range was displayed, not on initial
    /// mount or a progress counter. No user defaults or reading record.
    struct Session {
        private var identity: Identity?
        private var offeredEnd = false
        private(set) var visible: [Entry] = []

        mutating func offer(_ trigger: Trigger, identity current: Identity,
                            text: String, shown: IndexSet, subjects: [String],
                            finalRange: NSRange? = nil) {
            if identity != current {
                identity = current
                offeredEnd = false
                visible = []
            }
            guard current.valid else { visible = []; return }
            if trigger == .chapterEnd {
                // The final range must actually end at the original text end,
                // be nonempty and fully visited. One offer per identity.
                guard !offeredEnd, let last = finalRange, last.location >= 0,
                      last.length > 0, last.location <= text.utf16.count,
                      last.length == text.utf16.count - last.location,
                      Range(last, in:text) != nil,
                      shown.contains(integersIn: last.location..<text.utf16.count) else { return }
                offeredEnd = true
            }
            visible = ChapterSuggestions.entries(identity: current, text: text, shown: shown, subjects: subjects)
        }

        mutating func dismiss() { visible = [] }
        mutating func ignore() { dismiss() }

        /// Revalidate exact source identity and visit coverage before displaying
        /// a previously presented extract. No automatic reopen after dismissal.
        mutating func refresh(identity current: Identity, text: String, shown: IndexSet) {
            guard identity == current else {
                identity = current
                offeredEnd = false
                visible = []
                return
            }
            visible = visible.filter { $0.isCurrent(in: text, identity: current, shown: shown) }
        }
    }
}
