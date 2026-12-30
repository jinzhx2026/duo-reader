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
        let body = ContinuousText(edition.text.pages)
        let offset0 = body.starts[0] + 2, offset1 = body.starts[1] + 3
        let pin0 = body.mark(at:offset0,edition:key)!, pin1 = body.mark(at:offset1,edition:key)!
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted,.sortedKeys]
        let pin0Text = String(decoding:try encoder.encode(pin0),as:UTF8.self)
        let pin1Text = String(decoding:try encoder.encode(pin1),as:UTF8.self)
        var current = Data((#"  {"page":0,"bookmarks":[1],"visited":[0],"savedPassages":[ "# + pin0Text + "," + pin1Text + #" ],"annotations":{"0":{"text":"旧","important":false,"quote":"收信的地址却是一座早已停用的灯塔。","subject":"灯塔"}, "1":{"text":"兄弟","important":true,"quote":"雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。"}}}  "#).utf8)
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
        // One current-byte sequence spanning independent concrete reservation routes
        // and actual movement-source proposals. No command or old candidate is retried.
        let pendingReader = try openReader()
        let pendingLib = try existingLibrary(0,.save(text:"不能覆盖",important:false))
        let start = current
        let enter = D.Intent.explicitEntry(openingRaw:start,expectedPage:0,initialPoints:22)
        apply(enter)
        reject(enter)
        reject(readIntent(pendingReader,.delete(retainedQuote:block)))
        // A genuine stored original-bookmark command is distinct from an exact saved text pin.
        let entered = try S.readingRecord(from:current)
        let enteredData = entered.flowPosition!
        let enteredMark = try JSONDecoder().decode(PassageLocation.self,from:enteredData)
        let origin = body.starts[0], destination = body.starts[1]
        precondition(entered.page == 0 && enteredMark.sameStoredPin(body.mark(at:origin,edition:key)!))
        reject(.originalBookmarkJump(expectedOffset:origin,targetPage:2)) // not a current original bookmark
        let beforeOriginal = current
        let bookJump = D.Intent.originalBookmarkJump(expectedOffset:origin,targetPage:1)
        apply(bookJump)
        reject(bookJump) // old expected offset
        let jumped = try S.readingRecord(from:current)
        let jumpedData = jumped.flowPosition!
        let jumpedMark = try JSONDecoder().decode(PassageLocation.self,from:jumpedData)
        let direct = body.mark(at:destination,edition:key)!
        let canonicalEncoder = JSONEncoder()
        canonicalEncoder.outputFormatting = [.sortedKeys]
        let directData = try canonicalEncoder.encode(direct), admittedData = try canonicalEncoder.encode(jumpedMark)
        precondition(jumped.page == 1 && jumped.continuous == true && jumpedMark.sameStoredPin(direct) &&
                     admittedData == directData && jumped.notes == entered.notes &&
                     jumped.bookmarks == entered.bookmarks && jumped.seen == entered.seen)
        // Both changed slots are exact JSON tokens; leave all other raw bytes identical.
        let beforeText = String(decoding:beforeOriginal,as:UTF8.self)
        let oldToken = String(decoding:try JSONEncoder().encode(enteredData),as:UTF8.self)
        let newToken = String(decoding:try JSONEncoder().encode(jumpedData),as:UTF8.self)
        precondition(beforeText.components(separatedBy:oldToken).count == 2 &&
                     beforeText.components(separatedBy:"\"page\":0").count == 2)
        precondition(String(decoding:current,as:UTF8.self) ==
          beforeText.replacingOccurrences(of:"\"page\":0",with:"\"page\":1").replacingOccurrences(of:oldToken,with:newToken))
        precondition(D.propose(currentRaw:current,key:key,intent:.originalBookmarkJump(expectedOffset:destination,targetPage:1)) == .unchanged)
        // Use the actual distinct saved text pin to return to page0, then preserve the prior saved-jump test.
        let returnByPin = D.Intent.savedPinJump(openingRaw:current,expectedPage:1,expectedMode:true,
                       selected:pin0,targetPage:0,targetOffset:offset0)
        apply(returnByPin)
        reject(returnByPin)
        let active = current
        let jump = D.Intent.savedPinJump(openingRaw:active,expectedPage:0,expectedMode:true,
                      selected:pin1,targetPage:1,targetOffset:offset1)
        apply(jump)
        reject(jump)
        apply(.exitFlow(expectedOffset:offset1,absentMode:false))
        apply(.fixedPage(expected:1,target:0))
        // Same original page and record note, different raw movement history:
        // Library admission must not authorize its stale opening ticket.
        reject(pendingLib)
        let newReader = try openReader()
        let newLib = try existingLibrary(1,.save(text:"馆藏第二次",important:true))
        // A retired Reader ticket cannot consume a new ticket on either route.
        reject(readIntent(pendingReader,.delete(retainedQuote:block)))
        apply(readIntent(newReader,.save(text:"阅读第二次",important:false,retainedQuote:block)))
        reject(newLib)
        apply(try existingLibrary(1,.save(text:"馆藏第二次",important:true)))
        let settled = try S.readingRecord(from:current)
        precondition(settled.page == 0 && settled.continuous == false && settled.flowPoints == 22)
        precondition(settled.bookmarks == [1] && settled.seen == [0])
        precondition(settled.notes[0]?.text == "阅读第二次" && settled.notes[0]?.quote == block)
        precondition(settled.notes[1]?.text == "馆藏第二次" && settled.notes[1]?.quote == sibling.quote)
        precondition(settled.passageBookmarks.count == 2 &&
                     settled.passageBookmarks[0].sameStoredPin(pin0) && settled.passageBookmarks[1].sameStoredPin(pin1))
        let finalRaw = String(decoding:current,as:UTF8.self)
        precondition(finalRaw.range(of:pin0Text,options:.literal) != nil &&
                     finalRaw.range(of:pin1Text,options:.literal) != nil)
        precondition(D.propose(currentRaw:current,key:key,intent:.unsupported(.fixedBookmark)) == .unsupported(.fixedBookmark))
        precondition(D.propose(currentRaw:current,key:key,intent:.unsupported(.originalJumpWhileContinuous)) == .unsupported(.originalJumpWhileContinuous))
        // Distinct continuous-note route: leave every earlier mixed assertion intact.
        // Old fixed page0 and flow page1 differ; acknowledge fixed navigation back to page1 first.
        apply(.fixedPage(expected:0,target:1))
        let entryAgain = D.Intent.explicitEntry(openingRaw:current,expectedPage:1,initialPoints:nil)
        apply(entryAgain)
        let enteredAgain = try S.readingRecord(from:current)
        let priorFlow = try JSONDecoder().decode(PassageLocation.self,from:enteredAgain.flowPosition!)
        precondition(priorFlow.offset == offset1)
        let cn = BundledContinuousReaderNoteReservation(owner:readerOwner,session:session)
        typealias CN = BundledContinuousReaderNoteReservation
        let cnGeneration = UUID()
        func cnRoute(_ id:UUID?=nil) -> CN.Route {
            CN.Route(owner:readerOwner,session:session,edition:id ?? edition.editionID,key:key,
                     pages:edition.text.pages,subjects:edition.text.subjects,rendererGeneration:cnGeneration)
        }
        let cnRenderer = try cn.registerRenderer(cnRoute()).get()
        let originalPage2 = edition.text.pages[2]
        let paragraph2 = originalPage2.components(separatedBy:"\n\n")[1]
        let sourceOffset = body.starts[2] + originalPage2.range(of:paragraph2)!.lowerBound.utf16Offset(in:originalPage2)
        var scratch = enteredAgain
        let target = body.annotationTarget(at:sourceOffset,edition:key,into:&scratch)!
        precondition(target.page == 2 && target.offset == sourceOffset && target.quote == paragraph2)
        func cnAction() throws -> CN.Action {
            try cn.designateAction(cnRenderer,rawAtGesture:current,offeredOffset:sourceOffset,
                 offeredAcceptedOffset:target.offset,offeredPage:target.page,offeredQuote:paragraph2).get()
        }
        func cnOpen() throws -> CN.Opening {
            try cn.begin(cnAction(),acceptedRaw:current).get()
        }
        func cnIntent(_ open:CN.Opening,_ intent:CN.Intent,_ actualRoute:CN.Route?=nil) -> D.Intent {
            .continuousReaderNote(.init(reservation:cn,ticket:open.ticket,currentRoute:actualRoute ?? cnRoute(),
                                       editions:[edition],action:intent))
        }
        let premature = try cnAction()
        if case .failure(.record) = cn.begin(premature,acceptedRaw:current) {} else { preconditionFailure("before pair ACK") }
        let acceptedAction = try cnAction()
        apply(.continuousMove(expectedOffset:priorFlow.offset,targetOffset:target.offset))
        let accepted = current, createCN = try cn.begin(acceptedAction,acceptedRaw:accepted).get()
        precondition(createCN.quote == paragraph2 && createCN.initial == nil)
        let createdIntent = cnIntent(createCN,.save(text:"连续原文",important:true,retainedQuote:paragraph2))
        apply(createdIntent)
        reject(createdIntent)
        let createdCN = try S.readingRecord(from:current), atPair = try S.readingRecord(from:accepted)
        precondition(createdCN.notes[2]?.quote == paragraph2 && createdCN.notes[2]?.text == "连续原文" &&
                     createdCN.flowPosition == atPair.flowPosition && createdCN.notes[0] == settled.notes[0] &&
                     createdCN.notes[1] == settled.notes[1])
        // A current Library ticket and current continuous ticket are independent.
        // Foreign preflight consumes only the offered continuous ticket; Library still commits.
        let alien = try cnOpen()
        let libCurrent = try existingLibrary(2,.save(text:"馆藏连续更新",important:false))
        let alienIntent = cnIntent(alien,.delete(retainedQuote:paragraph2),cnRoute(UUID()))
        reject(alienIntent)
        reject(cnIntent(alien,.delete(retainedQuote:paragraph2)))
        apply(libCurrent)
        let staleCN = try cnOpen(), staleIntent = cnIntent(staleCN,.delete(retainedQuote:paragraph2))
        apply(try existingLibrary(2,.save(text:"馆藏较新",important:true)))
        reject(staleIntent)
        let stableCN = try cnOpen()
        // Rejected stale ticket must not consume the new continuous editor; fixed tickets cannot jump route.
        reject(staleIntent)
        reject(readIntent(pendingReader,.delete(retainedQuote:block)))
        apply(cnIntent(stableCN,.save(text:"连续修改",important:false,retainedQuote:paragraph2)))
        let revisedCN = try S.readingRecord(from:current)
        precondition(revisedCN.notes[2]?.text == "连续修改" && revisedCN.notes[2]?.quote == paragraph2 &&
                     revisedCN.flowPosition == atPair.flowPosition)
        let noChangeCN = try cnOpen(), noChangeIntent = cnIntent(noChangeCN,.save(text:"连续修改",important:false,retainedQuote:paragraph2))
        precondition(D.propose(currentRaw:current,key:key,intent:noChangeIntent) == .unchanged)
        reject(noChangeIntent)
        let delCN = try cnOpen()
        apply(cnIntent(delCN,.delete(retainedQuote:paragraph2)))
        precondition(current == accepted) // note-only operations round-trip exact accepted flow raw
        let afterCN = try S.readingRecord(from:current)
        precondition(afterCN.notes == settled.notes && afterCN.bookmarks == settled.bookmarks &&
                     afterCN.seen == settled.seen && afterCN.page == 2 && afterCN.continuous == true)
        precondition(afterCN.passageBookmarks.count == 2 && afterCN.passageBookmarks[0].sameStoredPin(pin0) &&
                     afterCN.passageBookmarks[1].sameStoredPin(pin1))
        print("E02_BUNDLED_ROOT_DISPATCHER_WITH_CONTINUOUS_READER_NOTE_ONLY_OK")
    }
}
