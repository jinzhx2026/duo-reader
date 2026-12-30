import Foundation

@main struct BundledOriginalBookmarkJumpDispatcherFixture {
    typealias D = BundledRootCommandDispatcher
    typealias S = StrictReadingRecordJSON
    @MainActor static func main() throws {
        let key = "reader.sample.mist", pages = LibraryText.harbor.pages
        let body = ContinuousText(pages)
        let oldOffset = body.starts[0] + 2, targetOffset = body.starts[2]
        let old = body.mark(at:oldOffset,edition:key)!
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        let oldToken = try encoder.encode(old).base64EncodedString()
        let oldPin = String(decoding:try encoder.encode(old),as:UTF8.self)
        let before = Data((#"  {"continuous":true,"page":0,"bookmarks":[2,0],"visited":[0],"flowPoints":24,"flowPosition":""# +
          oldToken + #"","savedPassages":[ "# + oldPin +
          #" ],"annotations":{"0":{"text":"原笔记","important":true,"quote":"信封上是她自己的字。"}}}  "#).utf8)
        func propose(_ raw:Data,_ expected:Int,_ target:Int,_ owner:String?=nil) -> D.Proposal {
            D.propose(currentRaw:raw,key:owner ?? key,intent:.originalBookmarkJump(expectedOffset:expected,targetPage:target))
        }
        guard case .proposed(let after) = propose(before,oldOffset,2) else { preconditionFailure("bookmarked original page jump") }
        let prior = try S.readingRecord(from:before), result = try S.readingRecord(from:after)
        let mark = try JSONDecoder().decode(PassageLocation.self,from:result.flowPosition!)
        precondition(result.page == 2 && result.continuous == true && mark.offset == targetOffset &&
                     mark.sameStoredPin(body.mark(at:targetOffset,edition:key)!))
        let first = String(decoding:before,as:UTF8.self), second = String(decoding:after,as:UTF8.self)
        let newToken = result.flowPosition!.base64EncodedString()
        precondition(second == first.replacingOccurrences(of:"\"page\":0",with:"\"page\":2")
                                    .replacingOccurrences(of:oldToken,with:newToken))
        precondition(result.bookmarks == prior.bookmarks && result.notes == prior.notes &&
                     result.seen == prior.seen && result.flowPoints == prior.flowPoints &&
                     result.passageBookmarks.count == 1 && result.passageBookmarks[0].sameStoredPin(old))
        precondition(propose(after,targetOffset,2) == .unchanged)
        precondition(propose(after,oldOffset,0) == .rejected) // delayed prior source offset
        precondition(propose(before,oldOffset,1) == .rejected) // not a current original bookmark
        precondition(propose(before,oldOffset,-1) == .rejected)
        precondition(propose(before,oldOffset,pages.count) == .rejected)
        precondition(propose(before,oldOffset,2,"reader.sample.river") == .rejected)
        let removed = Data(first.replacingOccurrences(of:"[2,0]",with:"[0]").utf8)
        precondition(propose(removed,oldOffset,2) == .rejected) // removed while sheet awaits dismissal
        let fixed = Data(first.replacingOccurrences(of:"\"continuous\":true",with:"\"continuous\":false").utf8)
        precondition(propose(fixed,oldOffset,2) == .rejected)
        let noMark = Data(first.replacingOccurrences(of:",\"flowPosition\":\"" + oldToken + "\"",with:"").utf8)
        precondition(propose(noMark,oldOffset,2) == .rejected)
        let changedPage = Data(first.replacingOccurrences(of:"\"page\":0",with:"\"page\":1").utf8)
        precondition(propose(changedPage,oldOffset,2) == .rejected)
        let moved = D.propose(currentRaw:after,key:key,intent:.continuousMove(expectedOffset:targetOffset,targetOffset:oldOffset))
        guard case .proposed(let newer) = moved else { preconditionFailure("existing pair move") }
        precondition(propose(newer,targetOffset,2) == .rejected)
        precondition(D.propose(currentRaw:before,key:key,intent:.unsupported(.originalJumpWhileContinuous)) == .unsupported(.originalJumpWhileContinuous))
        precondition(D.propose(currentRaw:before,key:key,intent:.unsupported(.fixedBookmark)) == .unsupported(.fixedBookmark))
        print("E02_ORIGINAL_BOOKMARK_JUMP_DISPATCH_PROPOSAL_ONLY_OK")
    }
}
