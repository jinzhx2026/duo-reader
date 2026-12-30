import Foundation

@main struct ImportedTextNoteIntentChecks {
    typealias N=ImportedTextNoteIntent
    typealias P=ImportedTextPositionIntent
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("E01_IMPORTED_NOTE_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded imported note intent fixture")
    }
    static func main() throws {
        let owner=UUID(),membership=UUID(),foreign=UUID(),key="owned."+String(repeating:"a",count:64)
        let identity=Data(repeating:0xAA,count:32),revision="import-1:"+String(repeating:"a",count:64)
        let paragraph="潮 e\u{301}。第二 👩‍🚀。末句。"
        func current(ownerID:UUID?=nil,member:UUID?=nil,generation:UInt64=1,book:String?=nil,
                     source:Data?=nil,rev:String?=nil,count:Int=12,target:Int=1,text:String?=nil,
                     kind:P.Kind = .textParagraphs,live:Bool=true)->N.Current {
            N.Current(ownerID:ownerID ?? owner,membershipEpoch:member ?? membership,editorGeneration:generation,
                      key:book ?? key,sourceIdentity:source ?? identity,sourceRevision:rev ?? revision,
                      paragraphCount:count,target:target,sourceParagraph:text ?? paragraph,kind:kind,live:live)
        }
        let position=P.Current(ownerID:owner,membershipEpoch:membership,positionEpoch:1,key:key,
                               sourceIdentity:identity,sourceRevision:revision,paragraphCount:12,kind:.textParagraphs,live:true)
        let prefix = #" { "\u0070age" : 0, "bookmarks":[2], "paragraphCount":12, "visited":[0], "#
        let targetMember = #""\u0031" : {"text":"old \"page\":99","important":true,"quote":"\u6F6E e\u0301。第二 👩‍🚀。","subject":"\u6F6E","evidenceTerms":["\u6F6E","第二"],"capturedRevision":"\#(revision)"}"#
        let otherMember = #""0" : {"text":"other old","important":true,"quote":"other"}"#
        let thirdMember = #""2" : {"text":"third","important":false,"quote":"third"}"#
        let suffix = #", "extracts":[{"index":1,"text":"\u6F6E","terms":["\u6F6E"],"capturedRevision":"\#(revision)","dwellRevision":"\#(revision)"}] } "#
        func field(_ members:String)->String { #""\u0061nnotations" : { "#+members+" }" }
        func raw(_ members:String)->String { prefix+field(members)+suffix }
        let initialText=raw(targetMember+" , "+otherMember)
        let initial=Data(initialText.utf8)
        let originalRecord=try StrictReadingRecordJSON.readingRecord(from:initial)
        guard let old=originalRecord.notes[1],old.quote.utf8.elementsEqual("潮 e\u{301}。第二 👩‍🚀。".utf8),
              old.capturedRevision==revision,old.evidenceTerms==["潮","第二"],
              case .success(let notePending)=N.prepare(current(),admittedData:initial),
              case .success(let positionPending)=P.prepare(position,admittedData:initial,target:10)
        else { fail("prepare") }
        let personal=N.Command.personal(text:" 新批注 ",important:false)
        let encodedText=String(data:try JSONEncoder().encode("新批注"),encoding:.utf8)!
        let editedMember=targetMember.replacingOccurrences(of:#""old \"page\":99""#,with:encodedText)
                                     .replacingOccurrences(of:#""important":true"#,with:#""important":false"#)
        let editExpected=Data(initialText.replacingOccurrences(of:targetMember,with:editedMember).utf8)
        let bothExpected=Data(String(data:editExpected,encoding:.utf8)!.replacingOccurrences(of:#""\u0070age" : 0"#,with:#""\u0070age" : 10"#).utf8)
        // Genuine two typed source helper orders, no concurrent actual store.
        guard case let .success(.changed(_,positioned,_))=P.propose(positionPending,live:position,latestData:initial),
              case let .success(.changed(noteBefore,noteAfter,page))=N.propose(notePending,live:current(),latestData:positioned,command:personal),
              noteBefore==positioned,noteAfter==bothExpected,page==1,
              case let .success(.changed(_,edited,_))=N.propose(notePending,live:current(),latestData:initial,command:personal),
              edited==editExpected,
              case let .success(.changed(positionBefore,positionAfter,_))=P.propose(positionPending,live:position,latestData:edited),
              positionBefore==edited,positionAfter==bothExpected
        else { fail("bothOrders") }
        let both=try StrictReadingRecordJSON.readingRecord(from:bothExpected)
        guard both.page==10,both.seen==[0],both.bookmarks==[2],
              both.notes[1]?.text=="新批注",both.notes[1]?.important==false,
              both.notes[1]?.quote.utf8.elementsEqual(old.quote.utf8)==true,
              both.notes[1]?.capturedRevision==old.capturedRevision,both.notes[1]?.evidenceTerms==old.evidenceTerms,
              both.notes[0]?.text=="other old",both.extracts==originalRecord.extracts
        else { fail("bothOrders") }
        // Latest unrelated flow/visit/note fields retained lexically; no
        // assertion that imported opaque flow data has valid UI semantics.
        let latestText=String(data:positioned,encoding:.utf8)!
            .replacingOccurrences(of:#""visited":[0]"#,with:#""visited":[0,10]"#)
            .replacingOccurrences(of:"other old",with:"other new")
            .replacingOccurrences(of:"] } ",with:#"], "continuous":true, "flowPosition":"YWJj", "flowPoints":24 } "#)
        let latest=Data(latestText.utf8),latestExpected=Data(latestText.replacingOccurrences(of:targetMember,with:editedMember).utf8)
        guard case let .success(.changed(before,after,_))=N.propose(notePending,live:current(),latestData:latest,command:personal),
              before==latest,after==latestExpected,
              case .success(.noChange(let unchanged))=N.propose(notePending,live:current(),latestData:latest,
                                                               command:.personal(text:old.text,important:old.important)),
              unchanged==latest else { fail("unrelated") }
        let preserved=try StrictReadingRecordJSON.readingRecord(from:latestExpected)
        guard preserved.page==10,preserved.seen==[0,10],preserved.continuous==true,
              preserved.flowPosition==Data("abc".utf8),preserved.flowPoints==24,
              preserved.notes[0]?.text=="other new",preserved.extracts==originalRecord.extracts
        else { fail("unrelated") }
        // Exact separator deletion in all dictionary positions.
        let variants=[
            (raw(targetMember+" , "+otherMember),targetMember+" ,"),
            (raw(otherMember+" , "+targetMember+" , "+thirdMember),targetMember+" ,"),
            (raw(otherMember+" , "+targetMember),", "+targetMember),
            (raw(targetMember),field(targetMember)+","),
            (prefix+field(targetMember)+" } ",", "+field(targetMember))
        ]
        for (text,removal) in variants {
            let actual=Data(text.utf8)
            guard case .success(let pending)=N.prepare(current(),admittedData:actual),
                  case let .success(.changed(before,after,target))=N.propose(pending,live:current(),latestData:actual,command:.deleteExplicitly),
                  target==1,before==actual,
                  after==Data(text.replacingOccurrences(of:removal,with:"").utf8),
                  try StrictReadingRecordJSON.readingRecord(from:after).notes[1]==nil
            else { fail("delete") }
        }
        // Actual position proposal also rebases safely after note deletion.
        guard case let .success(.changed(_,deleted,_))=N.propose(notePending,live:current(),latestData:initial,command:.deleteExplicitly),
              case let .success(.changed(_,deletedMoved,_))=P.propose(positionPending,live:position,latestData:deleted),
              case let .success(.changed(_,movedDeleted,_))=N.propose(notePending,live:current(),latestData:positioned,command:.deleteExplicitly),
              deletedMoved==movedDeleted,
              case .failure(.staleNote)=N.propose(notePending,live:current(),latestData:deleted,command:personal)
        else { fail("deleteOrder") }
        let concurrentNote=Data(initialText.replacingOccurrences(of:#"old \"page\":99"#,with:"different").utf8)
        let concurrentMetadata=Data(initialText.replacingOccurrences(of:#""evidenceTerms":["\u6F6E","第二"]"#,with:#""evidenceTerms":[]"#).utf8)
        for changed in [concurrentNote,concurrentMetadata,editExpected] {
            guard case .failure(.staleNote)=N.propose(notePending,live:current(),latestData:changed,command:personal),
                  case .failure(.staleNote)=N.propose(notePending,live:current(),latestData:changed,command:.deleteExplicitly)
            else { fail("staleNote") }
        }
        let contexts=[current(ownerID:foreign),current(member:foreign),current(generation:2),
                      current(book:"owned."+String(repeating:"b",count:64)),current(source:Data(repeating:8,count:32)),
                      current(rev:"import-2:"+String(repeating:"a",count:64)),current(count:13),current(target:2),
                      current(text:paragraph.replacingOccurrences(of:"e\u{301}",with:"é")),current(kind:.pdf),current(live:false)]
        for context in contexts {
            guard case .failure(.staleContext)=N.propose(notePending,live:context,latestData:initial,command:personal)
            else { fail("context") }
        }
        let bad=[#"{"page":0,"bookmarks":[],"paragraphCount":12,"annotations":null}"#,
                 initialText.replacingOccurrences(of:#""\u0070age" : 0"#,with:#""page":0,"\u0070age":0"#),
                 initialText.replacingOccurrences(of:"\"paragraphCount\":12",with:"\"paragraphCount\":13"),
                 initialText.replacingOccurrences(of:#""bookmarks":[2]"#,with:#""bookmarks":[2],"unknown":1"#)]
        for text in bad {
            guard case .failure(.invalidRecord)=N.prepare(current(),admittedData:Data(text.utf8)),
                  case .failure(.invalidRecord)=N.propose(notePending,live:current(),latestData:Data(text.utf8),command:personal)
            else { fail("admission") }
        }
        guard case .failure(.explicitDeleteRequired)=N.propose(notePending,live:current(),latestData:initial,command:.personal(text:" ",important:false)),
              case .failure(.invalidSource)=N.prepare(current(text:paragraph+old.quote),admittedData:initial),
              case .failure(.invalidSource)=N.prepare(current(text:paragraph.replacingOccurrences(of:"e\u{301}",with:"é")),admittedData:initial),
              case .failure(.invalidRecord)=N.prepare(current(),admittedData:nil)
        else { fail("admission") }
        print("E01_IMPORTED_TEXT_NOTE_LEXICAL_INTENT_OK")
    }
}
