import Foundation

@main
struct RTLComparisonChecks {
    static func main() {
        let layout = ReaderLayout(size: CGSize(width: 700, height: 800),
            division: CGRect(x: 400, y: 0, width: 20, height: 800), active: true)
        precondition(layout.spread && !layout.stacked && layout.spine == 410)
        for rtl in [false,true] {
            for second in [false,true] {
                let pane = layout.pages(for: .notes, second: second)
                let trailing = ReaderLayout.physicalPaneOnTrailing(second: second, rightToLeft: rtl)
                let physicalRight = trailing != rtl
                precondition(physicalRight == second)
                let origin = physicalRight ? layout.size.width - pane.size.width : 0
                let gap = layout.foldInset + 12
                let leading: CGFloat = trailing ? gap : 0
                let trailingInset: CGFloat = trailing ? 0 : gap
                let region = pane.paperToolRegion(leading: leading, trailing: trailingInset, rightToLeft: rtl)
                let count=7
                let capacity=max(1,Int((max(44,region.width-24)+3)/47))
                let rows=max(1,(count+capacity-1)/capacity), cols=max(1,(count+rows-1)/rows)
                let toolbar=CGFloat(cols*47-3+14)
                let center=origin+pane.size.width/2+region.offset
                precondition(second ? center-toolbar/2>=420 : center+toolbar/2<=400)
                precondition(origin == (second ? 410 : 0))
            }
        }
        print("RTL physical comparison pane checks passed")
    }
}
