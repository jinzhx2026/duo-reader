import Foundation

/// Adapter contract for an actual chapter-aware renderer, not a page counter.
/// The caller must independently establish chapter identity and revision-bound
/// original bytes and supply only fully displayed UTF-16 source ranges.
struct ChapterSuggestionPresentation {
    struct Source {
        let identity: ChapterSuggestions.Identity
        let text: String
        let subjects: [String]

        func matches(_ other: Source) -> Bool {
            identity == other.identity && text.utf8.elementsEqual(other.text.utf8)
        }
    }

    enum Arrival: Equatable {
        case mount, reflow, seek, backward, forwardLanding
    }

    /// The actual reader owns these facts; this adapter cannot infer them
    /// from mounting, a pagination counter, a simulated lab, or a seen record.
    struct Display: Equatable {
        let originalRanges: [NSRange]
        let foreground: Bool
        let unobscured: Bool
        let landed: Bool
        var eligible: Bool { foreground && unobscured && landed }
    }

    struct Ticket: Equatable {
        fileprivate let id = UUID()
    }

    private struct Pending {
        let ticket: Ticket
        let display: Display
        let arrival: Arrival
    }

    private var source: Source?
    private var pending: Pending?
    private var lastCommitted: IndexSet?
    private var shown = IndexSet()
    private var suggestions = ChapterSuggestions.Session()

    /// Bind exact bytes, not Swift String canonical equality. A replacement
    /// with the same claimed revision also clears all evidence and offers.
    private mutating func bind(_ current: Source) -> Bool {
        if source.map({ !$0.matches(current) }) ?? true {
            source = current
            pending = nil
            lastCommitted = nil
            shown = []
            suggestions = ChapterSuggestions.Session()
        }
        return current.identity.valid
    }

    private func coverage(_ display: Display, in text: String) -> IndexSet? {
        guard display.eligible, !display.originalRanges.isEmpty else { return nil }
        var ranges = IndexSet()
        let count = text.utf16.count
        for range in display.originalRanges {
            guard range.location >= 0, range.location <= count, range.length > 0,
                  range.length <= count - range.location,
                  Range(range, in: text) != nil else { return nil }
            ranges.insert(integersIn: range.location..<(range.location + range.length))
        }
        return ranges
    }

    /// Begin a ticket only for an actual active, fully displayed snapshot.
    /// Caller cancels/restarts on any intervening display, overlay, lifecycle,
    /// source, seek or reflow change, regardless of final apparent equality.
    mutating func begin(_ current: Source, display: Display, arrival: Arrival) -> Ticket? {
        guard bind(current) else { return nil }
        if pending != nil || arrival != .forwardLanding { lastCommitted = nil }
        pending = nil
        guard coverage(display, in: current.text) != nil else {
            interrupt()
            return nil
        }
        let ticket = Ticket()
        pending = Pending(ticket: ticket, display: display, arrival: arrival)
        return ticket
    }

    /// No inferred dwell from wall-clock samples: actual renderer must invoke
    /// after uninterrupted active dwell (e.g. its existing 1.4s task), and
    /// recheck original bytes and current display before invoking.
    @discardableResult
    mutating func commit(_ ticket: Ticket, current: Source, display: Display) -> Bool {
        guard bind(current), let work = pending, work.ticket == ticket else { return false }
        pending = nil
        guard work.display == display, let ranges = coverage(display, in: current.text) else {
            interrupt()
            return false
        }
        let previous = lastCommitted
        let end = current.text.utf16.count
        shown.formUnion(ranges)
        lastCommitted = ranges
        suggestions.refresh(identity: current.identity, text: current.text, shown: shown)
        // Only an actual forward landing from a committed non-final display
        // that reaches the original end. Initial mount at end, reflow to end,
        // or jump/seek to end cannot masquerade as a chapter-end event.
        guard work.arrival == .forwardLanding,
              let previous, let oldLast = previous.last, oldLast < end - 1,
              let newLast = ranges.last, newLast == end - 1,
              let final = ranges.rangeView.last, final.upperBound == end,
              final.lowerBound <= oldLast + 1 else { return true }
        suggestions.offer(.chapterEnd, identity: current.identity,
                          text: current.text, shown: shown, subjects: current.subjects,
                          finalRange: NSRange(location: final.lowerBound, length: final.count))
        return true
    }

    /// Invalidate pending dwell across overlay/lifecycle/reader transitions.
    /// Past proven coverage stays in memory, but no deferred automatic offer.
    mutating func interrupt() {
        pending = nil
        lastCommitted = nil
        suggestions.dismiss()
    }

    mutating func dismiss() { suggestions.dismiss() }
    mutating func ignore() { suggestions.ignore() }

    mutating func regenerate(_ current: Source, display: Display) {
        guard bind(current), coverage(display, in: current.text) != nil else {
            interrupt()
            return
        }
        suggestions.offer(.explicitRequest, identity: current.identity,
                          text: current.text, shown: shown, subjects: current.subjects)
    }

    /// UI obtains rows only by revalidating current exact source and active
    /// display. Label as local original extracts, not model-generated text.
    mutating func rows(_ current: Source, display: Display) -> [ChapterSuggestions.Entry] {
        guard bind(current), coverage(display, in: current.text) != nil else {
            interrupt()
            return []
        }
        suggestions.refresh(identity: current.identity, text: current.text, shown: shown)
        return suggestions.visible
    }
}
