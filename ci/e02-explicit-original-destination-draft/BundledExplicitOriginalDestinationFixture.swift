import Foundation

@main struct BundledExplicitOriginalDestinationFixture {
    typealias H = BundledExplicitOriginalDestination
    typealias S = StrictReadingRecordJSON
    static func main() throws {
        let key = "reader.sample.mist", pages = LibraryText.harbor.pages
        let body = ContinuousText(pages), oldOffset = body.starts[0]+2
        let old = body.mark(at:oldOffset,edition:key)!
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted,.sortedKeys]
        let oldData = try encoder.encode(old).base64EncodedString()
        let prettyPin = String(decoding:try encoder.encode(old),as:UTF8.self)
        let raw = Data((#"  { "page":0,"bookmarks":[2,0],"visited":[0],"continuous":true,"flowPoints":20,"flowPosition":""# +
                     oldData + #"","savedPassages":[ "# + prettyPin +
                     #" ],"annotations":{"0":{"text":"旧 e\u0301","important":true,"quote":"信封上是她自己的字。","capturedRevision":"旧"}} }  "#).utf8)
        var current = raw
        func invoke(_ route:H.Route,_ target:Int, opening:Data?=nil, page:Int=0, offset:Int?=nil, offeredKey:String?=nil) -> H.Proposal {
            H.propose(openingRaw:opening ?? current,currentRaw:current,key:offeredKey ?? key,
                      expectedPage:page,expectedOffset:offset ?? oldOffset,
                      acceptedTargetOffset:target,route:route)
        }
        func rejected(_ proposal:H.Proposal) { precondition(proposal == .rejected) }
        func accept(_ proposal:H.Proposal) {
            guard case .replacement(let new) = proposal, new != current else { preconditionFailure("expected replacement") }
            current = new
        }
        let target = body.starts[1], toc = H.Route.contents(targetPage:1)
        rejected(invoke(toc,target,page:1))
        rejected(invoke(toc,target,offset:oldOffset+1))
        rejected(invoke(toc,target+1))
        rejected(invoke(.contents(targetPage:-1),target))
        rejected(invoke(.untypedLampCallback,target))
        rejected(invoke(toc,target,offeredKey:"reader.sample.foreign"))
        accept(invoke(toc,target))
        let afterTOC = try S.readingRecord(from:current)
        precondition(afterTOC.page==1 && afterTOC.continuous == true && afterTOC.flowPoints==20)
        precondition((try! JSONDecoder().decode(PassageLocation.self,from:afterTOC.flowPosition!)).offset==target)
        rejected(invoke(toc,target,opening:raw,page:1,offset:target))
        precondition(invoke(toc,target,page:1,offset:target) == .unchanged)
        let quote = "那枚邮戳里有一只展翅的小鸟"
        let local = (pages[1] as NSString).range(of:quote,options:.literal).location
        precondition(local != NSNotFound && local>0)
        let exact = body.starts[1]+local
        let cit = H.Route.citation(addressKey:key,targetPage:1,quote:quote)
        rejected(invoke(cit,target,page:1,offset:target)) // no page-start substitution
        rejected(invoke(.citation(addressKey:key,targetPage:0,quote:quote),exact,page:1,offset:target))
        rejected(invoke(.citation(addressKey:"reader.sample.river",targetPage:1,quote:quote),exact,page:1,offset:target))
        rejected(invoke(.citation(addressKey:key,targetPage:0,quote:"灯塔"),body.starts[0]+5,page:1,offset:target))
        rejected(invoke(.citation(addressKey:key,targetPage:1,quote:""),target,page:1,offset:target))
        accept(invoke(cit,exact,page:1,offset:target))
        let afterCitation = try S.readingRecord(from:current)
        precondition(afterCitation.page==1 && afterCitation.continuous == true)
        precondition((try! JSONDecoder().decode(PassageLocation.self,from:afterCitation.flowPosition!)).offset==exact)
        precondition(afterCitation.bookmarks==[0,2] && afterCitation.seen==[0] && afterCitation.notes[0]?.capturedRevision=="旧")
        precondition(afterCitation.notes[0]?.quote=="信封上是她自己的字。" && afterCitation.notes[0]?.text.utf8.elementsEqual("旧 e\u{301}".utf8) == true)
        precondition(afterCitation.passageBookmarks.count==1 && afterCitation.passageBookmarks[0].sameStoredPin(old))
        let lexical = String(decoding:current,as:UTF8.self)
        precondition(lexical.hasPrefix("  { ") && lexical.hasSuffix(" }  ") && lexical.range(of:prettyPin,options:.literal) != nil)
        rejected(invoke(.untypedLampCallback,body.starts[2],page:1,offset:exact))
        let fixed = Data(String(decoding:raw,as:UTF8.self).replacingOccurrences(of:#""continuous":true"#,with:#""continuous":false"#).utf8)
        precondition(H.propose(openingRaw:fixed,currentRaw:fixed,key:key,expectedPage:0,expectedOffset:oldOffset,acceptedTargetOffset:target,route:toc) == .rejected)
        let foreignMark = body.mark(at:oldOffset,edition:"reader.sample.river")!
        let wrongMarkData = try encoder.encode(foreignMark).base64EncodedString()
        let wrongOld = Data(String(decoding:raw,as:UTF8.self).replacingOccurrences(of:oldData,with:wrongMarkData).utf8)
        precondition(H.propose(openingRaw:wrongOld,currentRaw:wrongOld,key:key,expectedPage:0,expectedOffset:oldOffset,acceptedTargetOffset:target,route:toc) == .rejected)
        let missingMark = Data(String(decoding:raw,as:UTF8.self).replacingOccurrences(of:#""flowPosition":""# + oldData + #"","#,with:"").utf8)
        precondition(H.propose(openingRaw:missingMark,currentRaw:missingMark,key:key,expectedPage:0,expectedOffset:oldOffset,acceptedTargetOffset:target,route:toc) == .rejected)
        // Distinct synthetic literal helper cases: no canonical equivalence,
        // partial Character or repeated literal allowed.
        precondition(H.uniqueLiteralOffset(in:"A e\u{301} 👩‍🚀 Z",quote:"e\u{301}")==2)
        precondition(H.uniqueLiteralOffset(in:"A e\u{301} Z",quote:"é") == nil)
        precondition(H.uniqueLiteralOffset(in:"A e\u{301} Z",quote:"e") == nil)
        precondition(H.uniqueLiteralOffset(in:"👩‍🚀 Z",quote:"👩") == nil)
        precondition(H.uniqueLiteralOffset(in:"👩‍🚀 Z",quote:"👩‍🚀")==0)
        precondition(H.uniqueLiteralOffset(in:"A A",quote:"A") == nil)
        print("E02_EXPLICIT_ORIGINAL_DESTINATION_PROPOSALS_ONLY_OK")
    }
}
