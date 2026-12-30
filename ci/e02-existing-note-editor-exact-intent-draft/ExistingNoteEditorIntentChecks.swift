import Foundation

@main struct ExistingNoteEditorIntentChecks {
    typealias E=ExistingNoteEditorIntent
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("E02_EXISTING_NOTE_EDITOR_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded existing-note intent fixture")
    }
    static func main() {
        let owner=UUID(),foreign=UUID()
        let key="owned."+String(repeating:"a",count:64)
        let source="潮声 e\u{301}。第二句 👩‍🚀。另句。"
        let quote="潮声 e\u{301}。第二句 👩‍🚀。"
        let next="另句。"
        let revision="fixture-r1"
        let digest=Data(repeating:7,count:32)
        var record=ReadingRecord(page:0)
        record.paragraphCount=1
        record.remember(0,text:quote,terms:["潮声","第二句"],verifiedRevision:revision)
        record.annotate(0,ReadingAnnotation(text:"原笔记",important:true,quote:quote,subject:"潮声"),verifiedRevision:revision)
        guard let old=record.notes[0],old.evidenceTerms==["潮声","第二句"],old.capturedRevision==revision else { fail("stock") }
        func current(_ note:ReadingAnnotation?=nil, ownerID:UUID?=nil, generation:UInt64=1,
                     storageKey:String?=nil,page:Int=0,sourceID:Data?=nil,
                     original:String?=nil,sourceRevision:String?="fixture-r1")->E.Current {
            E.Current(owner:ownerID ?? owner,generation:generation,key:storageKey ?? key,page:page,sourceIdentity:sourceID ?? digest,
                      sourceText:original ?? source,sourceRevision:sourceRevision,note:note ?? old)
        }
        guard case .success(let opening)=E.begin(current()),opening.exactQuote.utf8.elementsEqual(quote.utf8),
              opening.sourceSpan==E.Span(lower:0,upper:quote.utf8.count),
              case .success(.unchanged)=E.propose(opening,live:current(),choice:.retainOpened,text:old.text,important:old.important)
        else { fail("unchanged") }
        guard case let .success(.personalOnly(expected,fields))=E.propose(opening,live:current(),choice:.retainOpened,text:" 修订 ",important:false),
              E.noteExact(expected,old),fields.text=="修订",!fields.important,expected.quote.utf8.elementsEqual(quote.utf8),
              expected.capturedRevision==revision,expected.evidenceTerms==old.evidenceTerms,expected.subject==old.subject,
              E.noteExact(record.notes[0]!,old)
        else { fail("personal") }
        let span=E.Span(lower:quote.utf8.count,upper:source.utf8.count)
        guard case let .success(.explicitQuote(expected,replacement,selected))=E.propose(opening,live:current(),
              choice:.explicitSourceSpan(span),text:old.text,important:old.important),
              selected==span,E.noteExact(expected,old),replacement.quote.utf8.elementsEqual(next.utf8),
              replacement.subject==nil,replacement.evidenceTerms==nil,replacement.capturedRevision==nil,
              case .success(.unchanged)=E.propose(opening,live:current(),choice:.explicitSourceSpan(opening.sourceSpan),text:old.text,important:old.important)
        else { fail("explicit") }
        let stale=[current(ownerID:foreign),current(generation:2),current(storageKey:key+" "),current(page:1),
                   current(sourceID:Data(repeating:8,count:32)),current(original:source+"补"),
                   current(original:source.replacingOccurrences(of:"e\u{301}",with:"é")),
                   current(sourceRevision:"fixture-r2")]
        for live in stale {
            guard case .failure(.staleContext)=E.propose(opening,live:live,choice:.retainOpened,text:old.text,important:true) else { fail("context") }
        }
        var edited=old;edited.text="并发修改"
        var noTerms=old;noTerms.evidenceTerms=nil
        var emptyTerms=old;emptyTerms.evidenceTerms=[]
        let stockRebuilt=ReadingAnnotation(text:old.text,important:true,quote:old.quote,subject:old.subject)
        for note in [edited,noTerms,emptyTerms,stockRebuilt] {
            guard case .failure(.staleNote)=E.propose(opening,live:current(note),choice:.retainOpened,text:old.text,important:true) else { fail("note") }
        }
        let interior=source.utf8.firstIndex(of:0xCC)!
        let offset=source.utf8.distance(from:source.utf8.startIndex,to:interior)
        let emoji=source.utf8.firstIndex(of:0xF0)!
        let joiner=source.utf8.distance(from:source.utf8.startIndex,to:emoji)+4
        for bad in [E.Span(lower:offset,upper:quote.utf8.count),E.Span(lower:0,upper:offset),
                    E.Span(lower:joiner,upper:quote.utf8.count),
                    E.Span(lower:-1,upper:1),E.Span(lower:0,upper:source.utf8.count+1),E.Span(lower:0,upper:0)] {
            guard case .failure(.invalidSelection)=E.propose(opening,live:current(),choice:.explicitSourceSpan(bad),text:old.text,important:true) else { fail("range") }
        }
        let duplicateSelection=current(original:source+next)
        guard case .success(let duplicateOpened)=E.begin(duplicateSelection),
              case .failure(.invalidSelection)=E.propose(duplicateOpened,live:duplicateSelection,choice:.explicitSourceSpan(span),text:old.text,important:true)
        else { fail("range") }
        guard case .failure(.invalidOldQuote)=E.begin(current(original:source+quote)),
              case .failure(.invalidOldQuote)=E.begin(current(original:source.replacingOccurrences(of:"e\u{301}",with:"é"))),
              case .failure(.invalidContext)=E.begin(current(sourceRevision:"other")),
              case .failure(.invalidContext)=E.begin(current(sourceRevision:nil)),
              case .failure(.invalidContext)=E.begin(current(storageKey:"owned."+String(repeating:"A",count:64))),
              case .failure(.invalidContext)=E.begin(current(storageKey:"reader.sample.unknown",sourceRevision:nil)),
              case .failure(.deletionRequiresExplicitAction)=E.propose(opening,live:current(),choice:.retainOpened,text:"  ",important:false)
        else { fail("admission") }
        // Unverified bundled note with nil vs empty metadata must stay unverified.
        var bundled=ReadingAnnotation(text:"",important:true,quote:quote,subject:nil)
        bundled.evidenceTerms=[]
        let b=current(bundled,storageKey:"reader.sample.mist",sourceRevision:nil)
        guard case .success(let bOpened)=E.begin(b),
              case .success(.unchanged)=E.propose(bOpened,live:b,choice:.retainOpened,text:"",important:true),
              case let .success(.personalOnly(expected,fields))=E.propose(bOpened,live:b,choice:.retainOpened,text:"新的笔记",important:true),
              E.noteExact(expected,bundled),expected.evidenceTerms==[],expected.capturedRevision==nil,fields.text=="新的笔记"
        else { fail("bundled") }
        var n=bundled;n.evidenceTerms=nil
        guard case .failure(.staleNote)=E.propose(bOpened,live:current(n,storageKey:"reader.sample.mist",sourceRevision:nil),
                                                 choice:.retainOpened,text:"",important:true)
        else { fail("bundled") }
        print("E02_EXISTING_NOTE_EDITOR_EXACT_INTENT_OK")
    }
}
