import Foundation
@main struct TXTGraphemeSegmentationChecks {
    enum Failure: Error { case refused }
    static func rows(_ raw:String,_ expected:[String])throws {
        let actual=try StockTXTExcerpt.read(URL(fileURLWithPath:"/nonexistent/txt-pure-snapshot-sentinel.txt"),snapshot:Data(raw.utf8))
        guard actual.count==expected.count else {throw Failure.refused}
        for (a,b) in zip(actual,expected) {guard a.utf8.elementsEqual(b.utf8) else {throw Failure.refused}}
    }
    static func main()throws {
        let nfd=String(repeating:"e\u{0301}",count:350), emoji=String(repeating:"👩‍🚀",count:349)
        precondition(nfd.count==350 && nfd.utf8.count>350 && emoji.count==349)
        try rows(nfd+"X",[nfd,"X"])
        try rows("A"+emoji+"X",["A"+emoji,"X"])
        let a119=String(repeating:"a",count:119),a120=String(repeating:"a",count:120),b230=String(repeating:"b",count:230)
        try rows(a120+"。"+b230,[a120+"。",b230])
        try rows(a119+"。"+b230+"b",[a119+"。"+b230,"b"])
        try rows("\u{FEFF}  A \u{FEFF}\r\n！？\r\n\r\n B \n",["A","B"])
        print("TXT_GRAPHEME_SEGMENTATION_PRIOR_SCOPE_ONLY_OK")
    }
}
