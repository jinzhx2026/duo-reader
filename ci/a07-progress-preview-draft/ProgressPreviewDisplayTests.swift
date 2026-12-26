import Foundation

@main struct ProgressPreviewDisplayTests {
    static func main() {
        func key(_ layout: ReaderLayout) -> ProgressPreviewDisplay { .init(layout) }
        let portrait = ReaderLayout(size: CGSize(width: 402, height: 874))
        let landscape = ReaderLayout(size: CGSize(width: 874, height: 402))
        precondition(!portrait.spread && !landscape.spread)
        precondition(key(portrait) != key(landscape))
        precondition(key(portrait) == key(ReaderLayout(size: CGSize(width: 401, height: 873))))
        let vertical = CGRect(x: 498, y: 0, width: 4, height: 912)
        let horizontal = CGRect(x: 0, y: 454, width: 1000, height: 4)
        let inner = CGSize(width: 1000, height: 912)
        let a = ReaderLayout(size: inner, division: vertical, active: false, posture: .open)
        let b = ReaderLayout(size: inner, division: horizontal, active: true, posture: .partial)
        precondition(a.spread && b.spread && !a.stacked && b.stacked)
        precondition(key(a) != key(b))
        let sameAxis = ReaderLayout(size: inner, division: vertical, active: true, posture: .partial)
        precondition(key(a) == key(sameAxis))
        let closed = ReaderLayout(size: inner, division: vertical, active: true, posture: .closed)
        precondition(!closed.spread && key(closed) != key(a))
        // Original committed page and visit record are distinct from selection.
        var reading = ReadingRecord(page: 0)
        reading.visit(ReadingWindow(count: 12, spread: false, anchor: 0))
        let prior = reading
        let pending = 11
        let opened = key(portrait)
        if let target = key(landscape).confirmedPage(pending, opened: opened, count: 12) { reading.page = target }
        precondition(key(landscape).confirmedPage(pending, opened: nil, count: 12) == nil)
        precondition(key(landscape).confirmedPage(-1, opened: key(landscape), count: 12) == nil)
        precondition(key(landscape).confirmedPage(12, opened: key(landscape), count: 12) == nil)
        precondition(reading == prior && reading.seen == [0])
        if let target = key(landscape).confirmedPage(pending, opened: key(landscape), count: 12) { reading.page = target }
        reading.visit(ReadingWindow(count: 12, spread: false, anchor: reading.page))
        precondition(reading.page == 11 && reading.seen == [0, 11])
        print("A07_PROGRESS_DISPLAY_CONTEXT_OK")
    }
}
