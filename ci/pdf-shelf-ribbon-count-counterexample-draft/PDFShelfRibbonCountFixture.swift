import Foundation

/// Reproduces only the actual stock projection with controlled page-count
/// premise. This does not open a PDF or authorize a persisted source.
@main struct PDFShelfRibbonCountFixture {
    static func main() {
        let independentlySuppliedCount=4
        // CollectionStore currently creates one teaser page for each owned Book.
        let teaser=["合成封面预览"]
        let expected:[Float]=[1,1.0/3.0,-1.0/3.0,-1]
        var record=ReadingRecord()
        precondition(record.paragraphCount==nil)
        precondition(record.shelfBookmark(count:independentlySuppliedCount) == .unopened)
        var oldPositions=[Float](),correctContextPositions=[Float]()
        for page in 0..<independentlySuppliedCount {
            // Exact stock PDFVolume.select primary mutation body:
            // page + visit, not paragraphCount and not manual bookmarks.
            record.page=page
            record.visit(ReadingWindow(count:independentlySuppliedCount,spread:false,anchor:page))
            let before=record
            let old=record.shelfBookmark(count:record.paragraphCount ?? teaser.count)
            let context=record.shelfBookmark(count:independentlySuppliedCount)
            precondition(old.mark == .visited && old.position==0)
            precondition(context.mark == .visited && abs(context.position-expected[page])<0.0001)
            precondition(record==before && record.paragraphCount==nil && record.bookmarks.isEmpty &&
                         record.passageBookmarks.isEmpty && record.page==page)
            oldPositions.append(old.position);correctContextPositions.append(context.position)
        }
        precondition(Set(oldPositions).count==1 && Set(correctContextPositions).count==4)
        // A legitimate independently verified one-page source still stays at
        // center. Multi-page source identity/count cannot come from the teaser.
        var single=ReadingRecord()
        single.visit(ReadingWindow(count:1,spread:false,anchor:0))
        precondition(single.shelfBookmark(count:1).position==0)
        // Sample physical marker remains independent of numeric user pin.
        var sample=ReadingRecord(page:1)
        sample.visit(ReadingWindow(count:12,spread:false,anchor:1))
        sample.bookmarks=[4]
        let saved=sample
        let marker=sample.shelfBookmark(count:12)
        precondition(marker.mark == .visited && abs(marker.position-Float(1.0-2.0/11.0))<0.0001 && sample==saved)
        precondition(sample.bookmarks==[4] && sample.page==1)
        print("PDF_SHELF_RIBBON_STOCK_TEASER_COUNT_COUNTEREXAMPLE_ONLY_OK")
    }
}
