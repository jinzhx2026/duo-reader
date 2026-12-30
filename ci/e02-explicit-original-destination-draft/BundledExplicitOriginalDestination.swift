import Foundation

/// Dormant, app-free destination policy. The actual owner must first bind
/// the current mount, edition, event and authorization; this cannot do so.
enum BundledExplicitOriginalDestination {
    enum Route {
        case contents(targetPage: Int)
        case citation(addressKey: String, targetPage: Int, quote: String)
        case untypedLampCallback
    }
    enum Proposal: Equatable { case rejected, unchanged, replacement(Data) }

    static func uniqueLiteralOffset(in page: String, quote: String) -> Int? {
        guard !quote.isEmpty, quote.utf8.count <= page.utf8.count,
              quote.contains(where: { !$0.isWhitespace }) else { return nil }
        let hay = Array(page.utf8), needle = Array(quote.utf8)
        var found: Int?
        // Count literal occurrences, even if a repeated occurrence is not a
        // whole Character. Ambiguity must not choose a first match.
        for i in 0...(hay.count-needle.count) {
            if hay[i..<(i+needle.count)].elementsEqual(needle) {
                guard found == nil else { return nil }
                found = i
            }
        }
        guard let lower = found else { return nil }
        let upper = lower + needle.count
        var boundaries: [Int:Int] = [hay.count:page.utf16.count]
        for i in page.indices {
            guard let utf8 = i.samePosition(in: page.utf8) else { return nil }
            boundaries[page.utf8.distance(from:page.utf8.startIndex,to:utf8)] = i.utf16Offset(in: page)
        }
        guard let offset = boundaries[lower], boundaries[upper] != nil else { return nil }
        return offset
    }

    static func propose(openingRaw: Data, currentRaw: Data, key: String,
                        expectedPage: Int, expectedOffset: Int,
                        acceptedTargetOffset: Int, route: Route) -> Proposal {
        guard openingRaw == currentRaw else { return .rejected }
        let canonical: LibraryText
        switch Data(key.utf8) {
        case Data("reader.sample.mist".utf8): canonical = .harbor
        case Data("reader.sample.river".utf8): canonical = .river
        case Data("reader.sample.night".utf8): canonical = .night
        case Data("reader.sample.hills".utf8): canonical = .maps
        default: return .rejected
        }
        let pages = canonical.pages, body = ContinuousText(canonical.pages)
        guard let record = try? StrictReadingRecordJSON.readingRecord(from:currentRaw),
              record.continuous == true, record.page == expectedPage,
              let data = record.flowPosition,
              let old = try? JSONDecoder().decode(PassageLocation.self,from:data),
              old.offset == expectedOffset else { return .rejected }
        let targetPage: Int, offset: Int
        switch route {
        case .contents(let p):
            guard pages.indices.contains(p),
                  let printed = pages[p].firstIndex(where: { !$0.isWhitespace }) else { return .rejected }
            targetPage = p
            offset = body.starts[p] + printed.utf16Offset(in:pages[p])
        case .citation(let addressKey, let p, let quote):
            guard Data(addressKey.utf8) == Data(key.utf8), pages.indices.contains(p),
                  let exact = uniqueLiteralOffset(in:pages[p],quote:quote) else { return .rejected }
            targetPage = p
            offset = body.starts[p] + exact
        case .untypedLampCallback:
            return .rejected
        }
        guard offset == acceptedTargetOffset, body.sourcePage(at:offset) == targetPage else { return .rejected }
        do {
            switch try StrictReadingRecordJSON.proposeContinuousPair(in:currentRaw,key:key,pages:pages,acceptedOffset:offset) {
            case .unchanged: return .unchanged
            case .replacement(let raw): return .replacement(raw)
            }
        } catch { return .rejected }
    }
}
