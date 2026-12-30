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
        // Additional explicit entry + stored pin jump dispatch sequence,
        // retaining the exact earlier library reservation and denial cases.
        let nextPin = String(data:try encoder.encode(next),encoding:.utf8)!
        let entryRaw = Data((#"  { "page":0,"bookmarks":[2,0],"visited":[0],"savedPassages":[ "# + pin +
            "," + nextPin + #" ],"annotations":{"0":{"text":"旧","important":true,"quote":"信封上是她自己的字。"}} }  "#).utf8)
        var explicit = entryRaw
        func dispatch(_ intent: D.Intent) -> D.Proposal {
            D.propose(currentRaw: explicit, key:key, intent:intent)
        }
        func accept(_ intent: D.Intent) {
            guard case .proposed(let bytes) = dispatch(intent), bytes != explicit else { preconditionFailure("expected entry/jump proposal") }
            explicit = bytes
        }
        let staleEntry = D.Intent.explicitEntry(openingRaw:entryRaw,expectedPage:1,initialPoints:22)
        precondition(dispatch(staleEntry) == .rejected && explicit == entryRaw)
        let entry = D.Intent.explicitEntry(openingRaw:entryRaw,expectedPage:0,initialPoints:22)
        accept(entry)
        precondition(dispatch(entry) == .rejected) // old opening no longer current
        let active = try S.readingRecord(from:explicit)
        precondition(active.page == 0 && active.continuous == true && active.flowPoints == 22)
        precondition(try! JSONDecoder().decode(PassageLocation.self,from:active.flowPosition!).offset == body.starts[0])
        let opening = explicit
        precondition(dispatch(.savedPinJump(openingRaw:entryRaw,expectedPage:0,expectedMode:true,selected:next,targetPage:1,targetOffset:b)) == .rejected)
        precondition(dispatch(.savedPinJump(openingRaw:opening,expectedPage:0,expectedMode:false,selected:next,targetPage:1,targetOffset:b)) == .rejected)
        precondition(dispatch(.savedPinJump(openingRaw:opening,expectedPage:0,expectedMode:true,selected:next,targetPage:0,targetOffset:b)) == .rejected)
        precondition(dispatch(.savedPinJump(openingRaw:opening,expectedPage:0,expectedMode:true,selected:next,targetPage:1,targetOffset:b+1)) == .rejected)
        let notSaved = body.mark(at:b+1,edition:key)!
        precondition(dispatch(.savedPinJump(openingRaw:opening,expectedPage:0,expectedMode:true,selected:notSaved,targetPage:1,targetOffset:b+1)) == .rejected)
        accept(.savedPinJump(openingRaw:opening,expectedPage:0,expectedMode:true,selected:next,targetPage:1,targetOffset:b))
        precondition(dispatch(.savedPinJump(openingRaw:opening,expectedPage:0,expectedMode:true,selected:next,targetPage:1,targetOffset:b)) == .rejected)
        let afterJump = explicit
        precondition(dispatch(.savedPinJump(openingRaw:afterJump,expectedPage:1,expectedMode:true,selected:next,targetPage:1,targetOffset:b)) == .unchanged)
        accept(.exitFlow(expectedOffset:b,absentMode:false))
        let fixedForJump = explicit
        accept(.savedPinJump(openingRaw:fixedForJump,expectedPage:1,expectedMode:false,selected:old,targetPage:0,targetOffset:a))
        let final = try S.readingRecord(from:explicit)
        precondition(final.page == 0 && final.continuous == true && final.flowPoints == 22 &&
                     final.bookmarks == [0,2] && final.seen == [0] &&
                     final.notes[0]?.text == "旧" && final.notes[0]?.quote == "信封上是她自己的字。")
        precondition(final.passageBookmarks.count == 2 && final.passageBookmarks[0].sameStoredPin(old) &&
                     final.passageBookmarks[1].sameStoredPin(next))
        precondition((try! JSONDecoder().decode(PassageLocation.self,from:final.flowPosition!)).sameStoredPin(old))
        let explicitText = String(decoding:explicit,as:UTF8.self)
        precondition(explicitText.range(of:pin,options:.literal) != nil && explicitText.range(of:nextPin,options:.literal) != nil)
        precondition(dispatch(.unsupported(.fixedBookmark)) == .unsupported(.fixedBookmark))
        try BundledRootReaderNoteDispatcherFixture.run()
        print("E02_COMBINED_ROOT_DISPATCHER_FIXED_NOTE_ENTRY_JUMP_FIXTURE_OK")
    }
}

import Foundation

struct BundledRootReaderNoteDispatcherFixture {
    typealias D = BundledRootCommandDispatcher
    typealias RN = BundledReaderNoteReservation
    typealias R = BundledLibraryNoteReservation
    typealias A = BundledLibrarySourceAdmission
    typealias S = StrictReadingRecordJSON
    @MainActor static func run() throws {
        let key = "reader.sample.mist", readerOwner = UUID(), session = UUID(), libraryOwner = UUID()
        let edition = A.Edition(key:key,editionID:UUID(),title:"雾港来信",author:"林晚舟",text:.harbor,
                                isOwned:false,isPreparedImport:false)
        let generation = UUID()
        let page = edition.text.pages[0]
        let block = page.components(separatedBy:"\n\n")[2]
        let quote = "收信的地址却是一座早已停用的灯塔。"
        var current = Data(#"  {"page":0,"bookmarks":[1],"visited":[0],"annotations":{"0":{"text":"旧","important":false,"quote":"收信的地址却是一座早已停用的灯塔。","subject":"灯塔"}, "1":{"text":"兄弟","important":true,"quote":"雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。"}}}  "#.utf8)
        let reader = RN(owner:readerOwner,session:session), library = R(libraryOwnerID:libraryOwner)
        func route(_ editionID:UUID?=nil) -> RN.Route {
            RN.Route(owner:readerOwner,session:session,edition:editionID ?? edition.editionID,key:key,
                     pages:edition.text.pages,subjects:edition.text.subjects,page:0,compact:false,rendererGeneration:generation)
        }
        let renderer = try reader.registerRenderer(route()).get()
        func openReader() throws -> RN.Opening {
            let action = try reader.designateAction(renderer,blockIndex:1,offered:block).get()
            return try reader.begin(action,openingData:current).get()
        }
        func readIntent(_ open:RN.Opening,_ action:RN.Intent, _ changedRoute:RN.Route?=nil) -> D.Intent {
            .fixedReaderNote(.init(reservation:reader,ticket:open.ticket,currentRoute:changedRoute ?? route(),
                                  editions:[edition],action:action))
        }
        func existingLibrary(_ target:Int,_ intent:D.T.Intent) throws -> D.Intent {
            let record = try S.readingRecord(from:current), display = record.notes[target]!
            let mounted = [A.Mounted(key:key,title:edition.title,text:edition.text,record:record,isImported:false)]
            let presentation = library.designatePresentation()!
            guard case .success(let admitted) = A.admit(editions:[edition],mounted:mounted,requestedKey:key,
                requestedTarget:target,displayedNote:display,currentData:current,libraryOwnerID:libraryOwner,presentation:presentation),
                  case .success(let opening) = library.begin(presentation,context:admitted.context,openingData:current)
            else { preconditionFailure("Library admission") }
            return .libraryExistingNote(.init(reservation:library,ticket:opening.ticket,presentation:presentation,
                ownerID:libraryOwner,editions:[edition],mounted:mounted,target:target,displayed:display,action:intent))
        }
        func apply(_ intent:D.Intent) {
            guard case .proposed(let replacement) = D.propose(currentRaw:current,key:key,intent:intent), replacement != current
            else { preconditionFailure("proposal expected") }
            current = replacement
        }
        func reject(_ intent:D.Intent, _ offeredKey:String?=nil) {
            let before = current
            precondition(D.propose(currentRaw:current,key:offeredKey ?? key,intent:intent) == .rejected)
            precondition(current == before)
        }
        // Foreign canonical preflight must spend the matching Reader ticket, not the actual Library ticket.
        let first = try openReader(), libFirst = try existingLibrary(1,.save(text:"馆藏修改",important:true))
        let wrong = readIntent(first,.save(text:"不能写",important:true,retainedQuote:quote))
        reject(wrong,"reader.sample.foreign")
        reject(wrong)
        apply(libFirst)
        let sibling = try S.readingRecord(from:current).notes[1]!
        precondition(sibling.text == "馆藏修改")
        // Old failed ticket cannot consume the next current Reader editor.
        let second = try openReader()
        reject(wrong)
        apply(readIntent(second,.save(text:"阅读修改",important:true,retainedQuote:quote)))
        let afterEdit = try S.readingRecord(from:current)
        precondition(afterEdit.notes[0]?.text == "阅读修改" && afterEdit.notes[0]?.quote == quote && afterEdit.notes[1] == sibling)
        // Exact independent Library edit wins current bytes; stale Reader cannot overwrite it.
        let old = try openReader(), oldIntent = readIntent(old,.delete(retainedQuote:quote))
        apply(try existingLibrary(0,.save(text:"馆藏更新",important:false)))
        reject(oldIntent)
        let afterLib = try S.readingRecord(from:current)
        precondition(afterLib.notes[0]?.text == "馆藏更新" && afterLib.notes[1] == sibling)
        // Wrong actual edition id preflight consumes only that very ticket.
        let foreign = try openReader()
        reject(readIntent(foreign,.delete(retainedQuote:quote),route(UUID())))
        reject(readIntent(foreign,.delete(retainedQuote:quote)))
        // No turn/quote fallback: fresh action on exact current record is the only valid delete.
        let fresh = try openReader()
        apply(readIntent(fresh,.delete(retainedQuote:quote)))
        let afterDelete = try S.readingRecord(from:current)
        precondition(afterDelete.notes[0] == nil && afterDelete.notes[1] == sibling)
        let create = try openReader()
        precondition(create.quote == block && create.initial == nil)
        apply(readIntent(create,.save(text:"原文新笔记",important:true,retainedQuote:block)))
        let created = try S.readingRecord(from:current)
        precondition(created.notes[0]?.quote == block && created.notes[0]?.text == "原文新笔记" && created.notes[1] == sibling)
        let unchanged = try openReader()
        let noOp = readIntent(unchanged,.save(text:"原文新笔记",important:true,retainedQuote:block))
        precondition(D.propose(currentRaw:current,key:key,intent:noOp) == .unchanged)
        reject(noOp)
        let raw = String(decoding:current,as:UTF8.self)
        precondition(raw.hasPrefix("  {") && raw.hasSuffix("}  ") && raw.contains(#""bookmarks":[1]"#) && raw.contains(#""visited":[0]"#))
        precondition(D.propose(currentRaw:current,key:key,intent:.unsupported(.readerNoteOwner)) == .unsupported(.readerNoteOwner))
        // Original reader-note checks completed; combined main emits the terminal marker.
    }
}
