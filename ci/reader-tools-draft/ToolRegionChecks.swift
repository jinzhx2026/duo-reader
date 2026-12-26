import Foundation

@main
struct ToolRegionChecks {
    static func check(_ layout: ReaderLayout, _ leading: CGFloat, _ trailing: CGFloat,
                      rtl: Bool = false, _ expected: ClosedRange<CGFloat>) {
        let region = layout.paperToolRegion(leading: leading, trailing: trailing, rightToLeft: rtl)
        precondition(region.minX == expected.lowerBound && region.maxX == expected.upperBound)
        precondition(layout.size.width / 2 + region.offset == (expected.lowerBound + expected.upperBound) / 2)
        precondition(region.width == expected.upperBound - expected.lowerBound)
        for count in 1...8 where region.width >= 58 {
            // Same constants as ToolRows: 44pt content, 3pt gaps, 7pt outer pad.
            let capacity = max(1, Int((max(44, region.width - 24) + 3) / 47))
            let rows = max(1, (count + capacity - 1) / capacity)
            let cols = max(1, (count + rows - 1) / rows)
            let toolbar = CGFloat(cols * 47 - 3 + 14)
            precondition(toolbar <= region.width)
            precondition(44 <= region.width)
        }
    }
    static func main() {
        let phone = ReaderLayout(size: CGSize(width: 400, height: 800))
        check(phone, 0, 130, 0...270)
        check(phone, 0, 130, rtl: true, 130...400)
        check(phone, 30, 30, 30...370)
        let fold = ReaderLayout(size: CGSize(width: 700, height: 800),
            division: CGRect(x: 342, y: 0, width: 16, height: 800), active: true)
        check(fold, 0, 100, 358...600)
        check(fold, 0, 100, rtl: true, 358...700)
        check(fold, 0, 300, 0...342) // preferred right cannot fit one padded command
        check(fold, 0, 0, 358...700) // tie preserves right
        let stacked = ReaderLayout(size: CGSize(width: 700, height: 820),
            division: CGRect(x: 0, y: 400, width: 700, height: 20), active: true)
        check(stacked, 50, 20, 50...680)
        check(stacked, 50, 20, rtl: true, 20...650)
        let compare = fold.pages(for: .notes)
        check(compare, 20, 42, 20...308)
        check(compare, 20, 42, rtl: true, 42...330)
        print("paper region checks passed")
    }
}
