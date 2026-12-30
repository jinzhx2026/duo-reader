import Foundation
@main struct ImportedFirstVisitDeleteOrderChecks {
    static func main() throws {
        let owner=UUID(),member=UUID(),hex=String(repeating:"a",count:64)
        let key="owned."+hex,identity=Data(repeating:0xAA,count:32),rev="import-1:"+hex
        let p=ImportedTextPositionIntent.Current(ownerID:owner,membershipEpoch:member,positionEpoch:1,key:key,sourceIdentity:identity,sourceRevision:rev,paragraphCount:12,kind:.textParagraphs,live:true)
        let n=ImportedTextNoteIntent.Current(ownerID:owner,membershipEpoch:member,editorGeneration:1,key:key,sourceIdentity:identity,sourceRevision:rev,paragraphCount:12,target:1,sourceParagraph:"literal",kind:.textParagraphs,live:true)
        let raw=Data(#"{"page":0,"bookmarks":[],"paragraphCount":12, "annotations":{"1":{"text":"old","important":true,"quote":"literal"}} }"#.utf8)
        guard case .success(let pp)=ImportedTextPositionIntent.prepare(p,admittedData:raw,target:10),
              case .success(let np)=ImportedTextNoteIntent.prepare(n,admittedData:raw),
              case .success(.changed(_,let moved,_))=ImportedTextPositionIntent.propose(pp,live:p,latestData:raw),
              case .success(.changed(let nBefore,let pn,_))=ImportedTextNoteIntent.propose(np,live:n,latestData:moved,command:.deleteExplicitly),
              case .success(.changed(_,let deleted,_))=ImportedTextNoteIntent.propose(np,live:n,latestData:raw,command:.deleteExplicitly),
              case .success(.changed(let pBefore,let npRaw,_))=ImportedTextPositionIntent.propose(pp,live:p,latestData:deleted)
        else { preconditionFailure("proposal") }
        precondition(nBefore==moved && pBefore==deleted && pn != npRaw)
        precondition(pn==Data(#"{"page":10,"bookmarks":[],"paragraphCount":12, "visited":[10]}"#.utf8))
        precondition(npRaw==Data(#"{"page":10,"bookmarks":[],"paragraphCount":12 ,"visited":[10]}"#.utf8))
        let a=try StrictReadingRecordJSON.readingRecord(from:pn),b=try StrictReadingRecordJSON.readingRecord(from:npRaw)
        precondition(a==b && a.page==10 && a.seen==[10] && a.notes.isEmpty)
        print("IMPORTED_FIRST_VISIT_DELETE_ORDER_PRIOR_SCOPE_ONLY_OK")
    }
}
