import Foundation

@main struct PDFShelfMarkProjectionChecks {
    typealias P=PDFShelfMarkProjection
    enum Failure:Error {case refused}
    static let a=String(repeating:"a",count:64)
    static let b=String(repeating:"b",count:64)
    static func pair(_ record:ReadingRecord,count:Int=4,digest:String=a,reflow:Bool=false,points:Int=20,line:Int?=nil)throws -> IsolatedPDFPairEnvelope {
        let raw=try JSONEncoder().encode(record)
        let side=Data(("{\"page\":"+String(record.page)+",\"reflow\":"+(reflow ? "true":"false")+",\"points\":"+String(points)+(line.map{",\"line\":"+String($0)} ?? "")+"}").utf8)
        return try IsolatedPDFPairEnvelope.admit(primary:raw,sidecar:side,expectedDigest:digest,pageCount:count,lineCount:line==nil ? nil:4)
    }
    static func mark(_ page:Int,_ kind:ReadingRecord.ShelfMark,_ count:Int)->P.Result {
        let f=count==1 ? Float(0.5):Float(page)/Float(count-1)
        return .positioned(.init(mark:kind,position:1-2*f))
    }
    static func main()throws {
        var cases=0
        func check(_ actual:P.Result,_ expected:P.Result)throws {
            guard actual==expected else {throw Failure.refused};cases+=1
        }
        func project(_ p:IsolatedPDFPairEnvelope,_ count:Int=4,_ hash:String=a,_ lines:Int?=nil,frame:Data?=nil)throws -> P.Result {
            let before=try p.frame()
            let result=P.project(admitted:p,currentFrame:frame ?? before,expectedDigest:hash,pageCount:count,lineCount:lines)
            guard try p.frame()==before else{throw Failure.refused};return result
        }
        let fresh=try pair(ReadingRecord())
        try check(try project(fresh),.unopened)
        guard let foreign=PassageLocation(edition:"owned.foreign",chapter:"text",revision:"old",text:"Exact sentence.",selection:NSRange(location:0,length:5))
        else{throw Failure.refused}
        var passageOnly=ReadingRecord(page:2);passageOnly.addPassage(foreign)
        let passagePair=try pair(passageOnly)
        guard passagePair.record.shelfMark == .visited else{throw Failure.refused}
        try check(try project(passagePair),.hold)
        var otherSeen=ReadingRecord(page:3);otherSeen.visit(ReadingWindow(count:4,spread:false,anchor:0))
        let otherPair=try pair(otherSeen)
        guard otherPair.record.shelfBookmark(count:4).position == -1,otherPair.record.shelfMark == .visited else{throw Failure.refused}
        try check(try project(otherPair),.hold)
        var otherNote=ReadingRecord(page:3);otherNote.annotate(0,.init(text:"note",important:true,quote:"text",subject:nil))
        try check(try project(pair(otherNote)),.hold)
        var otherBookmark=ReadingRecord(page:3);otherBookmark.bookmarks=[0]
        try check(try project(pair(otherBookmark)),.hold)
        var current=otherNote;current.visit(ReadingWindow(count:4,spread:false,anchor:3))
        try check(try project(pair(current)),mark(3,.starred,4))
        var pinned=ReadingRecord(page:1);pinned.bookmarks=[1]
        try check(try project(pair(pinned)),mark(1,.visited,4))
        var annotated=ReadingRecord(page:2);annotated.annotate(2,.init(text:"note",important:false,quote:"text",subject:nil))
        try check(try project(pair(annotated)),mark(2,.annotated,4))
        var starred=ReadingRecord(page:0);starred.annotate(0,.init(text:"",important:true,quote:"text",subject:nil))
        try check(try project(pair(starred)),mark(0,.starred,4))
        var mixed=passageOnly;mixed.visit(ReadingWindow(count:4,spread:false,anchor:2))
        try check(try project(pair(mixed)),mark(2,.visited,4))
        var single=ReadingRecord();single.visit(ReadingWindow(count:1,spread:false,anchor:0))
        try check(try project(pair(single,count:1),1),mark(0,.visited,1))
        var singlePassage=ReadingRecord();singlePassage.addPassage(foreign)
        try check(try project(pair(singlePassage,count:1),1),.hold)
        try check(try project(pair(ReadingRecord(page:2))),.hold)
        var unknownFlow=ReadingRecord();unknownFlow.continuous=true;unknownFlow.flowPosition=Data([1,2]);unknownFlow.flowPoints=24
        try check(try project(pair(unknownFlow)),.hold)
        unknownFlow.visit(ReadingWindow(count:4,spread:false,anchor:0))
        try check(try project(pair(unknownFlow)),mark(0,.visited,4))
        let exactA=try pair(current),exactB=try pair(current,digest:b)
        try check(try project(exactA,4,a,nil,frame:exactB.frame()),.hold)
        try check(try project(exactA,4,b),.hold)
        try check(try project(exactA,3),.hold)
        var textCount=current;textCount.paragraphCount=4
        try check(try project(pair(textCount)),.hold)
        try check(try project(pair(current,reflow:true,line:2),4,a,2),.hold)
        try check(try project(pair(ReadingRecord(),reflow:true,points:26)),.hold)
        let changedSameDigest=try pair(annotated)
        try check(try project(exactA,4,a,nil,frame:changedSameDigest.frame()),.hold)
        guard cases==22 else{throw Failure.refused}
        print("PDF_SHELF_FIXED_POSITION_MARK_PROJECTION_ONLY_OK 22")
    }
}
