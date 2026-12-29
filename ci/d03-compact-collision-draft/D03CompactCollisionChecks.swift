import Foundation

@main struct D03CompactCollisionChecks {
    typealias Zone = LibrarySection
    static func check(_ zone: Zone, _ title: String, _ siblings: [(Zone, String)], _ expected: String?) {
        precondition(CategoryStrip.distinguishingDetail(for: zone, title: title, siblings: siblings) == expected,
                     "unexpected distinguishing detail for \(zone.code) \(title)")
    }
    static func main() {
        // Exact two names already present in CollectionStore's twin fixture.
        let first = "星港深空观测与航行档案甲"
        let second = "星港深空观测与航行档案乙"
        let twin: [(Zone, String)] = [(.literature, first), (.geography, second)]
        check(.literature, first, twin, "甲 · A")
        check(.geography, second, twin, "乙 · B")
        check(.literature, first, [(.literature, first), (.geography, "地理")], nil)
        // Disabled directions are absent from the actual caller's admitted sibling list.
        check(.literature, first, [(.literature, first)], nil)
        check(.literature, first, [], nil)
        let sameTail: [(Zone, String)] = [(.literature, "星港观测甲"), (.geography, "星港航行甲")]
        check(.literature, "星港观测甲", sameTail, "A")
        check(.geography, "星港航行甲", sameTail, "B")
        let identical: [(Zone, String)] = [(.literature, first), (.geography, first)]
        check(.literature, first, identical, "A")
        check(.geography, first, identical, "B")
        let short: [(Zone, String)] = [(.literature, "星港"), (.geography, second)]
        check(.literature, "星港", short, "A")
        check(.geography, second, short, "乙 · B")
        // Extended grapheme is one Swift Character; no UTF-16 model or slicing.
        let emojiA = "👩🏽‍🚀星航甲", emojiB = "👩🏽‍🚀星图乙"
        let graphemes: [(Zone, String)] = [(.astronomy, emojiA), (.cartography, emojiB)]
        precondition(String(emojiA.prefix(2)) == "👩🏽‍🚀星")
        check(.astronomy, emojiA, graphemes, "甲 · C")
        check(.cartography, emojiB, graphemes, "乙 · D")
        let four: [(Zone, String)] = [(.literature, "星港甲"), (.geography, "星港乙"),
                                      (.astronomy, "星港丙"), (.cartography, "星港丁")]
        let tails = ["甲 · A", "乙 · B", "丙 · C", "丁 · D"]
        let codes = ["A", "B", "C", "D"]
        let sameFour = Zone.allCases.map { ($0, first) }
        for i in 0..<four.count {
            precondition(four[i].0.code == codes[i])
            check(four[i].0, four[i].1, four, tails[i])
            check(four[i].0, first, sameFour, codes[i])
        }
        print("D03 pure compact collision helper: 21 cases passed")
    }
}
