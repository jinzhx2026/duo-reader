import Foundation

/// One integrated proposal sequence using actual selected lexical methods AND
/// actual Library designation/admission/submission. No root/editor/UI owner or
/// storage is constructed. Expected no-op/rejections do not return candidate bytes.
@main struct BundledRootDispatcherFixture {
    typealias D = BundledRootCommandDispatcher
    typealias S = StrictReadingRecordJSON
    typealias R = BundledLibraryNoteReservation
    typealias A = BundledLibrarySourceAdmission

    @MainActor static func main() throws {
        let key = "reader.sample.mist", pages = LibraryText.harbor.pages
        let body = ContinuousText(pages), owner = UUID()
        let a = body.starts[0] + 2, b = body.starts[1] + 3
        let old = body.mark(at:a, edition:key)!, next = body.mark(at:b, edition:key)!
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let pin = String(data:try encoder.encode(old), encoding:.utf8)!
        let markData = try encoder.encode(old).base64EncodedString()
        let raw = Data((#"  { "page":0,"bookmarks":[2,0],"visited":[0],"continuous":true,"flowPoints":20,"flowPosition":""# +
           markData + #"","savedPassages":[ "# + pin +
           #" ],"annotations":{"0":{"text":"旧 e\u0301","important":true,"quote":"信封上是她自己的字。","capturedRevision":"旧"}} }  "#).utf8)
        var current = raw
        func apply(_ intent: D.Intent) {
            guard case .proposed(let candidate) = D.propose(currentRaw:current,key:key,intent:intent), candidate != current
            else { preconditionFailure("expected unique proposal") }
            current = candidate
        }
        func reject(_ intent: D.Intent) {
            let before = current
            precondition(D.propose(currentRaw:current,key:key,intent:intent) == .rejected)
            precondition(current == before)
        }
        func unchanged(_ intent: D.Intent) {
            let before = current
            precondition(D.propose(currentRaw:current,key:key,intent:intent) == .unchanged)
            precondition(current == before)
        }
        // This dispatch sequence is not a duplicate codec fixture: old action
        // expectation is deliberately wrong after the first proposal.
        apply(.continuousMove(expectedOffset:a,targetOffset:b))
        reject(.continuousMove(expectedOffset:a,targetOffset:a))
        unchanged(.continuousMove(expectedOffset:b,targetOffset:b))
        let end0 = pages[0].utf16.count
        apply(.printedVisit(committedOffset:b,leaves:[NSRange(location:end0-3,length:4),NSRange(location:end0+1,length:12)]))
        reject(.flowPoints(expectedOffset:b,expectedPoints:22,targetPoints:24))
        apply(.flowPoints(expectedOffset:b,expectedPoints:20,targetPoints:24))
        apply(.insertPin(expectedOffset:b,mark:next,pinOffset:b,page:1))
        reject(.insertPin(expectedOffset:a,mark:next,pinOffset:b,page:1))
        apply(.deletePin(expectedOffset:b,mark:next))
        // Current typed root contract does not accept the missing operations.
        precondition(D.propose(currentRaw:current,key:key,intent:.unsupported(.savedPinJump)) == .unsupported(.savedPinJump))
        precondition(D.propose(currentRaw:current,key:key,intent:.unsupported(.readerNoteOwner)) == .unsupported(.readerNoteOwner))
        apply(.exitFlow(expectedOffset:b,absentMode:true))
        reject(.continuousMove(expectedOffset:b,targetOffset:a))
        apply(.fixedPage(expected:1,target:2))
        reject(.fixedPage(expected:1,target:3))
        apply(.fixedVisit(expected:2,spread:false,explicitFirstVisit:false))

        let edition = A.Edition(key:key,editionID:UUID(),title:"雾港来信",author:"林晚舟",text:.harbor,
                                isOwned:false,isPreparedImport:false)
        let reservation = R(libraryOwnerID:owner)
        func mounted() throws -> [A.Mounted] {
            [A.Mounted(key:key,title:edition.title,text:edition.text,record:try S.readingRecord(from:current),isImported:false)]
        }
        func existing(_ target: Int, _ action: D.T.Intent) throws -> D.Intent {
            let display = try S.readingRecord(from:current).notes[target]!
            let views = try mounted(), presentation = reservation.designatePresentation()!
            guard case .success(let admitted) = A.admit(editions:[edition],mounted:views,
                requestedKey:key,requestedTarget:target,displayedNote:display,currentData:current,
                libraryOwnerID:owner,presentation:presentation),
                case .success(let open) = reservation.begin(presentation,context:admitted.context,openingData:current)
            else { preconditionFailure("actual existing note admission") }
            return .libraryExistingNote(.init(reservation:reservation,ticket:open.ticket,presentation:presentation,
                ownerID:owner,editions:[edition],mounted:views,target:target,displayed:display,action:action))
        }
        let edit = try existing(0,.save(text:"新 e\u{301}",important:false))
        apply(edit)
        // Rebuild the exact current displayed context but reuse the spent actual
        // Library ticket; source re-admission succeeds, submission must reject.
        guard case .libraryExistingNote(let spent) = edit else { preconditionFailure() }
        let refreshed = try S.readingRecord(from:current).notes[0]!
        let refreshedViews = try mounted()
        guard case .success = A.admit(editions:[edition],mounted:refreshedViews,requestedKey:key,
            requestedTarget:0,displayedNote:refreshed,currentData:current,libraryOwnerID:owner,presentation:spent.presentation)
        else { preconditionFailure("fresh source for spent ticket") }
        reject(.libraryExistingNote(.init(reservation:reservation,ticket:spent.ticket,presentation:spent.presentation,
            ownerID:owner,editions:[edition],mounted:refreshedViews,target:0,displayed:refreshed,
            action:.save(text:"不能重放",important:true))))
        let views = try mounted(), pres = reservation.designatePresentation()!
        guard case .success(let open) = reservation.beginNew(pres,ownerID:owner,editions:[edition],
            mounted:views,key:key,target:1,displayedNote:nil,quote:"回信地址",subject:.subjectless,openingData:current)
        else { preconditionFailure("actual creation admission") }
        let create = D.Intent.libraryNewNote(.init(reservation:reservation,ticket:open.ticket,ownerID:owner,
            editions:[edition],mounted:views,target:1,displayed:nil,quote:"回信地址",subject:.subjectless,
            text:"新笔记",important:true))
        apply(create)
        reject(create)
        let withNew = try S.readingRecord(from:current)
        precondition(withNew.notes[1]?.quote == "回信地址" && withNew.notes[1]?.text == "新笔记")
        apply(try existing(1,.delete))
        let result = try S.readingRecord(from:current)
        precondition(result.notes[1] == nil && result.notes[0]?.text.utf8.elementsEqual("新 e\u{301}".utf8) == true)
        precondition(result.notes[0]?.quote == "信封上是她自己的字。" && result.notes[0]?.capturedRevision == "旧")
        precondition(result.page == 2 && result.seen == [0,1,2] && result.flowPoints == 24 && result.continuous == nil)
        precondition(result.passageBookmarks.count == 1 && result.passageBookmarks[0].sameStoredPin(old))
        precondition(result.bookmarks == [0,2])
        let text = String(decoding:current,as:UTF8.self)
        precondition(text.hasPrefix("  { ") && text.hasSuffix(" }  ") && text.contains(#""bookmarks":[2,0]"#))
        precondition(text.range(of:pin,options:.literal) != nil)
        precondition(D.propose(currentRaw:current,key:"reader.sample.foreign",intent:.fixedPage(expected:2,target:3)) == .rejected)
        precondition((try! S.readingRecord(from:raw)).page == 0)
        print("E02_BUNDLED_ROOT_COMMAND_DISPATCHER_PROPOSAL_ONLY_OK")
    }
}
