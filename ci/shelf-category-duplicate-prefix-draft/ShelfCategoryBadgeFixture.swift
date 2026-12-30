import Foundation

@main struct ShelfCategoryBadgeFixture {
    static func main() {
        let cases: [([String?], Int, Bool)] = [
            (["文学", "自然地理", "天文", "地图"], 0, false),
            (["中国文学", "中国地理", "天文", "地图"], 0, true),
            (["中国文学", "中国地理", "天文", "地图"], 1, true),
            (["中国文学", "中国地理", "天文", "地图"], 2, false),
            (["文学 · 2", "文学 · 3", "文学 · 4", "文学 · 5"], 3, true),
            (["文学 · 2", "文学 · 3", nil, nil], 0, true),
            (["空位", nil, nil, nil], 0, false),
            ([nil, nil, nil, nil], 1, false),
            (["文", "文学", "天文", nil], 0, false),
            (["", "", "文学", nil], 0, false),
            (["👩‍🚀潮汐", "👩‍🚀潮流", nil, nil], 0, true),
            (["e\u{301}A文学", "éA地理", nil, nil], 1, true),
            (["文学", "文学", nil, nil], -1, false),
            (["文学", "文学", nil, nil], 4, false),
            (["文学", nil, nil, nil], 1, false)
        ]
        for (i, item) in cases.enumerated() {
            precondition(ShelfCategoryBadge.needsCode(labels: item.0, index: item.1) == item.2, "projection case \(i)")
        }
        print("SHELF_CATEGORY_DUPLICATE_PREFIX_PROJECTION_OK")
    }
}
