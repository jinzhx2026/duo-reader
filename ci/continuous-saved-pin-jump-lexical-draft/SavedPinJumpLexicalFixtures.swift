import Foundation

@main struct SavedPinJumpLexicalFixtures {
    static func data(_ s: String) -> Data { Data(s.utf8) }
    static func encoded<T: Encodable>(_ v:T) throws -> String {
        String(decoding: try JSONEncoder().encode(v), as: UTF8.self)
    }
    static func reject(_ f: () throws -> StrictReadingRecordJSON.ContinuousPairProposal) {
        do { _ = try f(); preconditionFailure("expected rejection") } catch {}
    }
    static func main() throws {
        let key = "reader.sample.mist", pages = LibraryText.harbor.pages
        let body = ContinuousText(pages)
        let old = body.mark(at: body.starts[0], edition:key)!
        let target = body.mark(at: body.starts[1], edition:key)!
        let sibling = body.mark(at: body.starts[2], edition:key)!
        let oldData = try JSONEncoder().encode(old)
        let oldToken = try encoded(oldData)
        let targetJSON = try encoded(target), siblingJSON = try encoded(sibling)
        let staleJSON = targetJSON.replacingOccurrences(of: "\"revision\":\"1\"", with:"\"revision\":\"0\"")
        precondition(staleJSON != targetJSON)
        let stale = try JSONDecoder().decode(PassageLocation.self, from:data(staleJSON))
        precondition(!stale.sameStoredPin(target) && body.locate(stale, edition:key) == target.offset)
        let marks = targetJSON + " , " + siblingJSON
        let tail = #" ,"bookmarks":[0,2],"visited":[0],"flowPoints":24,"annotations":{"2":{"text":"保留","important":true,"quote":"另一段"}}}"#
        func raw(_ page: Int=0, _ mode: String="false", _ flow: String?=nil,
                 _ pins:String?=nil) -> Data {
            data("{\"savedPassages\" : [" + (pins ?? marks) + "], \"page\" : " + String(page) +
                 ", \"continuous\" : " + mode + ", \"flowPosition\" : " + (flow ?? oldToken) + tail)
        }
        func propose(_ bytes:Data, _ selected: PassageLocation?=nil) throws -> StrictReadingRecordJSON.ContinuousPairProposal {
            try StrictReadingRecordJSON.proposeSavedPinJump(in:bytes,key:key,pages:pages,selected:selected ?? target)
        }
        let before = raw()
        let admittedBefore = try StrictReadingRecordJSON.readingRecord(from:before)
        guard case .replacement(let after) = try propose(before) else { preconditionFailure("expected jump") }
        let admittedAfter = try StrictReadingRecordJSON.readingRecord(from:after)
        let nextData = admittedAfter.flowPosition!
        let next = try JSONDecoder().decode(PassageLocation.self,from:nextData)
        precondition(next.sameStoredPin(target) && admittedAfter.page == 1 && admittedAfter.continuous == true)
        let nextToken = try encoded(nextData)
        precondition(after == raw(1,"true",nextToken))
        precondition(admittedBefore.passageBookmarks.count == admittedAfter.passageBookmarks.count &&
                     zip(admittedBefore.passageBookmarks,admittedAfter.passageBookmarks).allSatisfy { $0.0.sameStoredPin($0.1) })
        precondition(admittedAfter.bookmarks == admittedBefore.bookmarks && admittedAfter.notes == admittedBefore.notes &&
                     admittedAfter.seen == admittedBefore.seen && admittedAfter.flowPoints == admittedBefore.flowPoints)
        let repeatResult = try propose(after)
        precondition(repeatResult == .unchanged)
        let modeOnly = raw(1,"false",nextToken)
        guard case .replacement(let becameFlow) = try propose(modeOnly) else { preconditionFailure("expected mode change") }
        precondition(becameFlow == after)
        reject { try propose(raw(), old) } // valid canonical text but not a saved pin
        reject { try propose(raw(0,"false",nil,targetJSON + "," + targetJSON)) }
        reject { try propose(raw(0,"false",nil,staleJSON), stale) } // legacy relocation remains unsupported
        reject { try propose(raw(0,"false",nil,targetJSON + "," + staleJSON)) } // ambiguous same source offset
        reject { try propose(raw(0,"null")) } // explicit Bool only
        reject { try propose(raw(2)) } // old page/current mark inconsistency held, even fixed mode
        let noFlow = data(String(decoding:before,as:UTF8.self).replacingOccurrences(of:", \"flowPosition\" : " + oldToken,with:""))
        let noMode = data(String(decoding:before,as:UTF8.self).replacingOccurrences(of:", \"continuous\" : false",with:""))
        reject { try propose(noFlow) }
        reject { try propose(noMode) }
        reject { try StrictReadingRecordJSON.proposeSavedPinJump(in:before,key:"reader.sample.river",pages:pages,selected:target) }
        print("DUO_EXACT_SAVED_PIN_JUMP_LEXICAL_FIXTURE_OK")
    }
}
