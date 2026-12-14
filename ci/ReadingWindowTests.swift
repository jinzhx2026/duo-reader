import Foundation

@main struct ReadingWindowTests {
    static func main() {
        for count in 0...100 {
            for spread in [false, true] {
                for anchor in -1...count {
                    let w = ReadingWindow(count: count, spread: spread, anchor: anchor)
                    precondition(w.base % w.step == 0 && w.base <= w.anchor)
                    precondition(w.texturePages.allSatisfy { (0..<count).contains($0) })
                    let folded = ReadingWindow(count: count, spread: !spread, anchor: w.anchor)
                    precondition(folded.anchor == w.anchor)
                    if let next = w.next {
                        let after = ReadingWindow(count: count, spread: spread, anchor: next)
                        precondition(after.previous == w.base && next < count)
                    } else {
                        precondition(w.base + w.step >= count)
                    }
                }
            }
        }
        let end = ReadingWindow(count: 12, spread: true, anchor: 11)
        precondition(end.base == 10 && end.previous == 8 && end.target(for: 1) == nil)
        let mid = ReadingWindow(count: 12, spread: true, anchor: 5)
        precondition(mid.texturePages == [3, 4, 5, 6])
        let start = Date()
        for direction: CGFloat in [-1, 1] {
            let land = PageLanding(start: start, from: direction * 0.3, projected: direction * 0.7, window: mid)
            precondition(land.target == (direction == 1 ? 6 : 2))
            precondition(land.progress(at: start) == direction * 0.3)
            precondition(land.progress(at: start.addingTimeInterval(1)) == direction)
            let cancel = PageLanding(start: start, from: direction * 0.8, projected: 0, window: mid)
            precondition(cancel.target == nil && cancel.progress(at: start.addingTimeInterval(1)) == 0)
        }
        let suite = "test.\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: suite)!
        defer { defaults.removePersistentDomain(forName: suite) }
        var saved = ReadingRecord(page: 5)
        saved.toggleBookmark()
        saved.page = 2
        saved.toggleBookmark()
        saved.save(key: "first", store: defaults)
        precondition(ReadingRecord.load(key: "first", count: 12, store: defaults) == saved)
        precondition(ReadingRecord.load(key: "second", count: 12, store: defaults) == ReadingRecord())
        let shorter = ReadingRecord.load(key: "first", count: 3, store: defaults)
        precondition(shorter.bookmarks == [2] && shorter.page == 2)
        saved.toggleBookmark()
        precondition(saved.bookmarks == [5])
        print("ReadingRecord: separate books, restart, deletion and clamping passed")
        print("ReadingWindow: boundaries, fold anchors, textures and landings passed")
    }
}
