import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

@main struct ReadingWindowTests {
    static func main() {
        for width: CGFloat in [280, 375, 466, 669, 951] {
            var prior = ReturnBend(width: width, depth: 0, fold: 1)
            for i in 1...100 {
                let d = CGFloat(i) / 100
                let bend = ReturnBend(width: width, depth: d, fold: 1)
                precondition(bend.radius > prior.radius && bend.bow > prior.bow)
                precondition(bend.stack > prior.stack && bend.remaining < prior.remaining)
                precondition(bend.radius <= min(22, width * 0.049) + 0.00001)
                precondition(bend.stack + bend.bow < bend.radius)
                precondition(bend.setback(0) > bend.setback(bend.stack))
                precondition(bend.setback(bend.radius) == 0)
                let lifted = ReturnBend(width: width, depth: d, fold: 0.5)
                precondition(lifted.radius < bend.radius && lifted.stack < bend.stack)
                prior = bend
            }
        }
        print("Folded margin: 500 depth and width cases passed")
        testCurl()
        testHingeLayout()
        testArchive()
        testKnowledgeMap()
        for count in 0...100 {
            for spread in [false, true] {
                for anchor in -1...count {
                    let w = ReadingWindow(count: count, spread: spread, anchor: anchor)
                    precondition(w.base % w.step == 0 && w.base <= w.anchor)
                    let printed = w.texturePages()
                    let replay = w.texturePages(replayingReturn: true)
                    precondition(printed.union(replay).allSatisfy { (0..<count).contains($0) })
                    if !spread {
                        precondition(printed == Set([w.previous, w.next == nil ? nil : w.base].compactMap { $0 }))
                    }
                    if let next = w.next {
                        let first = TurningLeaf(base: w.base, spread: spread, backward: false)
                        let last = TurningLeaf(base: next, spread: spread, backward: true)
                        let used = [first.front, first.back, last.front, last.back].compactMap { $0 }
                        precondition(replay == Set(used))
                    } else {
                        precondition(replay.isEmpty)
                    }
                    var required = Set<Int>()
                    for backwards in [false, true] {
                        guard let target = backwards ? w.previous : w.next else { continue }
                        let leaf = TurningLeaf(base: w.base, spread: spread, backward: backwards)
                        required.insert(leaf.front)
                        if spread {
                            guard let reverse = leaf.back else { preconditionFailure("Missing reverse") }
                            precondition(leaf.front + 1 == reverse)
                            required.insert(reverse)
                            precondition(![leaf.underLeft, leaf.underRight].contains(reverse))
                            precondition(leaf.underLeft == (backwards ? target : w.base))
                            precondition(leaf.underRight == (backwards ? w.base : target) + 1)
                        } else {
                            precondition(leaf.front == (backwards ? target : w.base))
                            precondition(leaf.underRight == (backwards ? w.base : target) && leaf.back == nil)
                        }
                        let sign: CGFloat = backwards ? -1 : 1
                        let travel = sign / (spread || backwards ? 1 : 2)
                        let advance = PageLanding(start: Date(), from: travel * 0.1,
                                                  projected: travel * 0.36, window: w)
                        let cancel = PageLanding(start: Date(), from: travel * 0.1,
                                                 projected: travel * 0.34, window: w)
                        precondition(advance.target == target && cancel.target == nil)
                    }
                    precondition(required == printed)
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
        let bookmark = ReadingWindow(count: 12, spread: false, anchor: 2)
        precondition(bookmark.texturePages() == [1, 2])
        precondition(bookmark.texturePages(replayingReturn: true) == [2])
        print("Paper: live and scripted forward/return prints cover exactly the moving faces for 0...100 pages")
        for size in [CGSize(width: 466, height: 875), CGSize(width: 875, height: 466)] {
            let cover = ReaderLayout(size: size)
            precondition(!cover.spread && cover.pageSize == size && cover.controlsOffset == 0)
        }
        let wide = CGSize(width: 951, height: 669)
        let vertical = CGRect(x: 450, y: 0, width: 51, height: 669)
        let flat = ReaderLayout(size: wide, division: vertical)
        precondition(flat.spread && !flat.stacked && flat.foldInset == 0)
        let half = ReaderLayout(size: wide, division: vertical, active: true)
        precondition(half.spread && !half.stacked && half.foldInset == 25.5)
        precondition(wide.width / 2 + half.controlsOffset - 140 >= vertical.maxX)
        let tall = ReaderLayout(size: CGSize(width: 669, height: 951),
                                division: CGRect(x: 0, y: 445, width: 669, height: 61), active: true)
        precondition(tall.stacked && tall.turnLength == 475.5 && tall.foldInset == 30.5)
        precondition(tall.pageSize.height * 2 == tall.size.height)
        print("ReaderLayout: cover rotations, open and both fold axes passed")
        let end = ReadingWindow(count: 12, spread: true, anchor: 11)
        precondition(end.base == 10 && end.previous == 8 && end.target(for: 1) == nil)
        let mid = ReadingWindow(count: 12, spread: true, anchor: 5)
        precondition(mid.texturePages() == [3, 4, 5, 6])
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
        let body = ContinuousText(["雾🌊", "e\u{301}", "回信"])
        precondition(body.starts == [0, 5, 9])
        precondition(body.sourcePage(at: -1) == nil && body.sourcePage(at: 11) == nil)
        precondition(body.sourcePage(at: 4) == 0 && body.sourcePage(at: 5) == 1)
        precondition(body.sourcePage(at: 8) == 1 && body.sourcePage(at: 9) == 2)
        let legacy = Data(#"{"page":2,"bookmarks":[2,5]}"#.utf8)
        let old = try! JSONDecoder().decode(ReadingRecord.self, from: legacy)
        precondition(old.continuous == nil && old.flowPosition == nil && old.bookmarks == [2, 5])
        precondition(old.passageBookmarks.isEmpty)
        precondition(body.firstPrintedOffset(in: NSRange(location: 3, length: 2)) == nil)
        precondition(body.firstPrintedOffset(in: NSRange(location: 3, length: 4)) == 5)
        precondition(body.firstPrintedOffset(in: NSRange(location: 7, length: 4)) == 9)
        var visits = ReadingRecord(page: 2)
        visits.visitPrinted([NSRange(location: 3, length: 2)], in: body)
        precondition(visits.seen.isEmpty && visits.shelfMark == .unopened)
        visits.visitPrinted([NSRange(location: 3, length: 4), NSRange(location: 7, length: 4)], in: body)
        precondition(visits.seen == [1, 2] && visits.page == 2 && visits.shelfMark == .visited)
        let priorVisits = visits
        visits.visitPrinted([NSRange(location: 5, length: 6)], in: body)
        precondition(visits == priorVisits)
        var crossing = ReadingRecord()
        crossing.visitPrinted([NSRange(location: 1, length: 9)], in: body)
        precondition(crossing.seen == [0, 1, 2] && crossing.page == 0)
        let gaps = ContinuousText(["甲", "", "   ", "乙"])
        var sparse = ReadingRecord()
        sparse.visitPrinted([NSRange(location: 0, length: gaps.text.utf16.count)], in: gaps)
        precondition(sparse.seen == [0, 3])
        print("Printed visits: separators, blank pages, Unicode and spread coverage passed")
        let wave = body.mark(at: 1, edition: "a")!
        let accent = body.mark(at: 5, edition: "a")!
        precondition(body.mark(at: 2, edition: "a") == nil)
        precondition(body.mark(at: 6, edition: "a") == nil)
        precondition(PassageLocation(edition: "a", chapter: "continuous", revision: "1", text: body.text,
                                     selection: NSRange(location: 5, length: 1)) == nil)
        let family = ContinuousText(["👨‍👩‍👧‍👦家"])
        precondition(family.mark(at: 2, edition: "a") == nil)
        precondition(family.mark(at: 11, edition: "a")?.quote == "家")
        precondition(body.locate(wave, edition: "b") == nil)
        let shifted = ContinuousText(["序", "雾🌊", "e\u{301}", "回信"])
        precondition(shifted.locate(wave, edition: "a") == 4)
        let repeated = ContinuousText(["序", body.text, body.text])
        precondition(repeated.locate(wave, edition: "a") == nil)
        var marked = old
        marked.addPassage(wave)
        marked.addPassage(accent)
        marked.addPassage(wave)
        precondition(marked.passageBookmarks == [accent, wave])
        marked.save(key: "pins", store: defaults)
        var restored = ReadingRecord.load(key: "pins", count: 12, store: defaults)
        precondition(restored == marked)
        let returned = restored.passageBookmarks.last!
        let target = body.locate(returned, edition: "a")!
        precondition(body.resume(at: target, edition: "a", into: &restored))
        precondition(restored.page == 0 && restored.bookmarks == old.bookmarks)
        let previous = restored
        precondition(!body.resume(at: -1, edition: "a", into: &restored))
        precondition(restored == previous)
        restored.removePassage(wave)
        precondition(restored.passageBookmarks == [accent] && restored.bookmarks == old.bookmarks)
        print("Passage bookmarks: Unicode, relocation, ambiguity, restart and independent deletion passed")
        var saved = ReadingRecord(page: 5)
        saved.continuous = true
        saved.flowPoints = 22
        saved.flowPosition = Data("passage".utf8)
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
