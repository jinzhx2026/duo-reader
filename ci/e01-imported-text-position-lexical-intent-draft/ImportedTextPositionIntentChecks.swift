import Foundation

@main struct ImportedTextPositionIntentChecks {
    typealias P=ImportedTextPositionIntent
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("E01_IMPORTED_POSITION_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded imported position intent fixture")
    }
    static func main() throws {
        let owner=UUID(),membership=UUID(),foreign=UUID()
        let key="owned."+String(repeating:"a",count:64),identity=Data(repeating:0xAA,count:32)
        func current(ownerID:UUID?=nil,member:UUID?=nil,position:UInt64=1,book:String?=nil,
                     source:Data?=nil,revision:String="import-1:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",count:Int=12,
                     kind:P.Kind = .textParagraphs,live:Bool=true)->P.Current {
            P.Current(ownerID:ownerID ?? owner,membershipEpoch:member ?? membership,positionEpoch:position,
                      key:book ?? key,sourceIdentity:source ?? identity,sourceRevision:revision,
                      paragraphCount:count,kind:kind,live:live)
        }
        let original = #" { "\u0070age" : 0, "bookmarks" : [2], "paragraphCount" : 12, "visited" : [0], "annotations" : {"1":{"text":"old \"page\":99","important":true,"quote":"\u6F6E e\u0301 👩‍🚀","subject":"\u6F6E","evidenceTerms":["\u6F6E"],"capturedRevision":"import-1:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}, "extracts":[{"index":1,"text":"\u6F6E","terms":["\u6F6E"],"capturedRevision":"import-1:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","dwellRevision":"import-1:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}] } "# 
        let initial=Data(original.utf8)
        let updated=original.replacingOccurrences(of:#"old \"page\":99"#,with:#"new \"page\":99"#)
        let latest=Data(updated.utf8)
        let stale=try StrictReadingRecordJSON.readingRecord(from:initial)
        let fresh=try StrictReadingRecordJSON.readingRecord(from:latest)
        guard stale.notes[1]?.text=="old \"page\":99",fresh.notes[1]?.text=="new \"page\":99",
              stale.notes[1]?.capturedRevision=="import-1:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",fresh.extracts?.first?.dwellRevision=="import-1:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
              case .success(let request)=P.prepare(current(),admittedData:initial,target:10)
        else { fail("stock") }
        // Concrete stock cached keep witness (no store): old note survives
        // in old whole record even after a separate latest note update.
        var stockCached=stale
        stockCached.paragraphCount=12;stockCached.page=10
        if stockCached.seen.isEmpty { stockCached.visit(ReadingWindow(count:12,spread:false,anchor:10)) }
        let cachedBytes=try JSONEncoder().encode(stockCached)
        guard try StrictReadingRecordJSON.readingRecord(from:cachedBytes).notes[1]?.text=="old \"page\":99"
        else { fail("stock") }
        let expected=Data(updated.replacingOccurrences(of:#""\u0070age" : 0"#,with:#""\u0070age" : 10"#).utf8)
        guard case let .success(.changed(before,after,position))=P.propose(request,live:current(),latestData:latest),
              before==latest,after==expected,position==10 else { fail("edit") }
        let chosen=try StrictReadingRecordJSON.readingRecord(from:after)
        guard chosen.page==10,chosen.notes[1]?.text=="new \"page\":99",
              chosen.notes[1]?.capturedRevision=="import-1:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",chosen.notes[1]?.evidenceTerms==["潮"],
              chosen.seen==[0],chosen.bookmarks==[2],chosen.extracts==fresh.extracts
        else { fail("edit") }
        // Actual stock note edit/delete path independent of queued position.
        var edited=fresh
        edited.annotate(1,ReadingAnnotation(text:"latest stock edit",important:true,quote:fresh.notes[1]!.quote,subject:"潮"))
        let encoder=JSONEncoder();encoder.outputFormatting=[.sortedKeys]
        let editedBytes=try encoder.encode(edited)
        let editedExpected=Data(String(data:editedBytes,encoding:.utf8)!.replacingOccurrences(of:#""page":0"#,with:#""page":10"#).utf8)
        guard case let .success(.changed(editBefore,editAfter,_))=P.propose(request,live:current(),latestData:editedBytes),
              editBefore==editedBytes,editAfter==editedExpected,
              try StrictReadingRecordJSON.readingRecord(from:editAfter).notes[1]?.text=="latest stock edit"
        else { fail("stockEdit") }
        var deleted=edited
        deleted.annotate(1,ReadingAnnotation(text:"",important:false,quote:edited.notes[1]!.quote,subject:nil))
        let deletedBytes=try encoder.encode(deleted)
        let deletedExpected=Data(String(data:deletedBytes,encoding:.utf8)!.replacingOccurrences(of:#""page":0"#,with:#""page":10"#).utf8)
        guard deleted.notes.isEmpty,
              case let .success(.changed(deleteBefore,deleteAfter,_))=P.propose(request,live:current(),latestData:deletedBytes),
              deleteBefore==deletedBytes,deleteAfter==deletedExpected,
              try StrictReadingRecordJSON.readingRecord(from:deleteAfter).notes.isEmpty
        else { fail("delete") }
        guard case .success(let noChange)=P.prepare(current(),admittedData:initial,target:0),
              case .success(.noChange(let unchanged))=P.propose(noChange,live:current(),latestData:deletedBytes),
              unchanged==deletedBytes
        else { fail("noop") }
        let absent=Data(#" { "page":0, "bookmarks":[], "paragraphCount":12, "annotations":{}  } "#.utf8)
        let absentExpected=Data(#" { "page":5, "bookmarks":[], "paragraphCount":12, "annotations":{}  ,"visited":[5]} "#.utf8)
        guard case .success(let first)=P.prepare(current(),admittedData:absent,target:5),
              case let .success(.changed(_,initialVisit,_))=P.propose(first,live:current(),latestData:absent),
              initialVisit==absentExpected,
              try StrictReadingRecordJSON.readingRecord(from:initialVisit).seen==[5]
        else { fail("firstVisit") }
        let empty=Data("{\"page\":0,\"bookmarks\":[],\"paragraphCount\":12,\"visited\":[ \t ]}".utf8)
        let emptyExpected=Data("{\"page\":0,\"bookmarks\":[],\"paragraphCount\":12,\"visited\":[0 \t ]}".utf8)
        var prefixed=Data([0xA5]);prefixed.append(empty)
        let slice=prefixed.dropFirst()
        guard case .success(let samePage)=P.prepare(current(),admittedData:slice,target:0),
              case let .success(.changed(_,visit,_))=P.propose(samePage,live:current(),latestData:slice),
              visit==emptyExpected
        else { fail("firstVisit") }
        let contexts=[current(ownerID:foreign),current(member:foreign),current(position:2),
                      current(book:"owned."+String(repeating:"b",count:64)),
                      current(source:Data(repeating:8,count:32)),current(revision:"fixture-r2"),
                      current(count:13),current(kind:.pdf),current(live:false)]
        for context in contexts {
            guard case .failure(.staleContext)=P.propose(request,live:context,latestData:latest) else { fail("context") }
        }
        let pageChanged=Data(updated.replacingOccurrences(of:#""\u0070age" : 0"#,with:#""\u0070age" : 2"#).utf8)
        let seenChanged=Data(updated.replacingOccurrences(of:#""visited" : [0]"#,with:#""visited" : [0,1]"#).utf8)
        for data in [pageChanged,seenChanged] {
            guard case .failure(.stalePosition)=P.propose(request,live:current(),latestData:data) else { fail("position") }
        }
        let bad=[#"{"page":0,"bookmarks":[]}"#,
                 #"{"page":0,"bookmarks":[],"paragraphCount":13}"#,
                 #"{"page":0,"bookmarks":[],"paragraphCount":12,"visited":null}"#,
                 #"{"page":0,"bookmarks":[],"paragraphCount":12,"visited":[0,0]}"#,
                 #"{"page":0,"bookmarks":[],"paragraphCount":12,"\u0070age":0}"#,
                 #"{"page":0,"bookmarks":[],"paragraphCount":12,"unknown":1}"#,
                 #"{"page":0.0,"bookmarks":[],"paragraphCount":12}"#,
                 #"{"page":0,"bookmarks":[],"paragraphCount":12,"visited":[12]}"#,
                 #"{"page":0,"bookmarks":[],"paragraphCount":12,"continuous":true}"#]
        for text in bad {
            let raw=Data(text.utf8)
            guard case .failure(.invalidRecord)=P.prepare(current(),admittedData:raw,target:1),
                  case .failure(.invalidRecord)=P.propose(request,live:current(),latestData:raw)
            else { fail("admission") }
        }
        guard case .failure(.invalidRecord)=P.prepare(current(),admittedData:nil,target:1),
              case .failure(.invalidRecord)=P.propose(request,live:current(),latestData:nil),
              case .failure(.invalidTarget)=P.prepare(current(),admittedData:initial,target:12),
              case .failure(.invalidContext)=P.prepare(current(book:"reader.sample.mist"),admittedData:initial,target:1),
              case .failure(.invalidContext)=P.prepare(current(kind:.pdf),admittedData:initial,target:1)
        else { fail("admission") }
        print("E01_IMPORTED_TEXT_POSITION_LEXICAL_INTENT_OK")
    }
}
