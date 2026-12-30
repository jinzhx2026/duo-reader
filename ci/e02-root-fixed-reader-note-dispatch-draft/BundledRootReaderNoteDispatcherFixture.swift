import Foundation

@main struct BundledRootReaderNoteDispatcherFixture {
    typealias D = BundledRootCommandDispatcher
    typealias RN = BundledReaderNoteReservation
    typealias R = BundledLibraryNoteReservation
    typealias A = BundledLibrarySourceAdmission
    typealias S = StrictReadingRecordJSON
    @MainActor static func main() throws {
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
        print("E02_ROOT_FIXED_READER_NOTE_DISPATCH_PROPOSAL_ONLY_OK")
    }
}
