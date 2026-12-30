import Foundation

@main struct BundledContinuousReaderNoteReservationFixtures {
    typealias C = BundledContinuousReaderNoteReservation
    typealias S = StrictReadingRecordJSON
    @MainActor static func main() throws {
        let key = "reader.sample.mist", owner = UUID(), session = UUID(), edition = UUID(), epoch = UUID()
        let pages = LibraryText.harbor.pages, source = LibraryText.harbor
        let body = ContinuousText(pages)
        let oldOffset = body.starts[0] + 2
        let oldMark = body.mark(at:oldOffset,edition:key)!
        let oldToken = try JSONEncoder().encode(oldMark).base64EncodedString()
        let sibling = #"{"text":"旁注","important":true,"quote":"灯塔"}"#
        let initial = Data((#"  {"page":0,"continuous":true,"flowPoints":24,"bookmarks":[0,2],"visited":[0],"annotations":{"0":"# +
                          sibling + #"},"flowPosition":""# + oldToken + #""}  "#).utf8)
        let para = pages[1].components(separatedBy:"\n\n")[1]
        let targetOffset = body.starts[1] + pages[1].range(of:para)!.lowerBound.utf16Offset(in:pages[1])
        let old = try S.readingRecord(from:initial)
        var scratch = old
        let target = body.annotationTarget(at:targetOffset,edition:key,into:&scratch)!
        precondition(target.page == 1 && target.offset == targetOffset && target.quote == para)
        func route(_ generation:UUID?=nil, _ who:UUID?=nil) -> C.Route {
            C.Route(owner:who ?? owner,session:session,edition:edition,key:key,pages:pages,
                    subjects:source.subjects,rendererGeneration:generation ?? epoch)
        }
        let c = C(owner:owner,session:session), renderer = try c.registerRenderer(route()).get()
        func action(_ raw:Data, _ r:C.Renderer, _ offset:Int?=nil, _ accepted:Int?=nil,
                    _ page:Int=1, _ quote:String?=nil) -> Result<C.Action,C.Rejection> {
            c.designateAction(r,rawAtGesture:raw,offeredOffset:offset ?? targetOffset,
                              offeredAcceptedOffset:accepted ?? targetOffset,offeredPage:page,offeredQuote:quote ?? para)
        }
        func move(_ raw:Data,_ offset:Int) throws -> Data {
            switch try S.proposeContinuousPair(in:raw,key:key,pages:pages,acceptedOffset:offset) {
            case .replacement(let next): return next
            case .unchanged: return raw
            }
        }
        let accepted = try move(initial,targetOffset)
        // No editor before the precise pair is present, even with current gesture.
        let pending = try action(initial,renderer).get()
        if case .failure(.record) = c.begin(pending,acceptedRaw:initial) {} else { preconditionFailure("pre-ACK") }
        if case .failure(.stale) = c.begin(pending,acceptedRaw:accepted) {} else { preconditionFailure("spent") }
        if case .failure(.literal) = action(initial,renderer,nil,targetOffset+1) {} else { preconditionFailure("wrong snapped offset") }
        if case .failure(.literal) = action(initial,renderer,nil,nil,0) {} else { preconditionFailure("wrong page") }
        if case .failure(.literal) = action(initial,renderer,nil,nil,1,"伪原文") {} else { preconditionFailure("wrong quote") }
        if case .failure(.literal) = action(initial,renderer,body.starts[1]-1) {} else { preconditionFailure("separator") }
        let priorAction = try action(initial,renderer).get()
        if case .failure(.literal) = action(initial,renderer,nil,nil,1,"伪原文") {} else { preconditionFailure("new invalid gesture") }
        if case .failure(.stale) = c.begin(priorAction,acceptedRaw:accepted) {} else { preconditionFailure("invalid current gesture must retire prior") }
        let a = try action(initial,renderer).get(), b = try action(initial,renderer).get()
        if case .failure(.stale) = c.begin(a,acceptedRaw:accepted) {} else { preconditionFailure("old gesture") }
        let open = try c.begin(b,acceptedRaw:accepted).get()
        precondition(open.initial == nil && open.quote == para)
        guard case .proposal(let created) = c.submit(open.ticket,currentRoute:route(),currentData:accepted,
              intent:.save(text:"连续笔记",important:true,retainedQuote:para)) else { preconditionFailure("create") }
        let createdRecord = try S.readingRecord(from:created), acceptedRecord = try S.readingRecord(from:accepted)
        precondition(createdRecord.notes[1]?.quote == para && createdRecord.notes[0] == old.notes[0] &&
                     createdRecord.flowPosition == acceptedRecord.flowPosition && createdRecord.page == 1 &&
                     createdRecord.continuous == true && createdRecord.bookmarks == old.bookmarks && createdRecord.seen == old.seen)
        precondition(String(decoding:created,as:UTF8.self).contains(sibling))
        precondition(c.submit(open.ticket,currentRoute:route(),currentData:created,intent:.delete(retainedQuote:para)) == .rejected(.stale))
        // Same page but another precise flow mark is not the admitted target.
        let wrongMark = try move(created,targetOffset+1), waiting = try action(created,renderer).get()
        if case .failure(.record) = c.begin(waiting,acceptedRaw:wrongMark) {} else { preconditionFailure("changed flow mark") }
        let staleNote = try action(created,renderer).get()
        let changed = try S.proposeFixedNotePersonalTokens(in:created,count:pages.count,target:1,text:"另一个编辑",important:true)
        if case .failure(.note) = c.begin(staleNote,acceptedRaw:changed) {} else { preconditionFailure("newer note before ACK") }
        let editAction = try action(created,renderer).get()
        let edit = try c.begin(editAction,acceptedRaw:created).get()
        precondition(c.submit(edit.ticket,currentRoute:route(),currentData:created,
                     intent:.save(text:"改",important:true,retainedQuote:"伪原文")) == .rejected(.literal))
        let fresh = try action(created,renderer).get()
        let editing = try c.begin(fresh,acceptedRaw:created).get()
        c.cancel(edit.ticket)
        guard case .proposal(let edited) = c.submit(editing.ticket,currentRoute:route(),currentData:created,
               intent:.save(text:"修改",important:false,retainedQuote:para)) else { preconditionFailure("edit") }
        let updated = try S.readingRecord(from:edited)
        precondition(updated.notes[1]?.text == "修改" && updated.notes[1]?.quote == para &&
                     updated.flowPosition == createdRecord.flowPosition && updated.notes[0] == old.notes[0])
        let noAction = try action(edited,renderer).get(), noEdit = try c.begin(noAction,acceptedRaw:edited).get()
        precondition(c.submit(noEdit.ticket,currentRoute:route(),currentData:edited,
                     intent:.save(text:"修改",important:false,retainedQuote:para)) == .unchanged)
        let oldAction = try action(edited,renderer).get(), oldEditor = try c.begin(oldAction,acceptedRaw:edited).get()
        let nextEpoch=UUID(), newRenderer = try c.registerRenderer(route(nextEpoch)).get()
        c.revokeRenderer(renderer)
        precondition(c.submit(oldEditor.ticket,currentRoute:route(),currentData:edited,intent:.delete(retainedQuote:para)) == .rejected(.stale))
        if case .failure(.stale) = action(edited,renderer) {} else { preconditionFailure("old renderer") }
        let stale = try action(edited,newRenderer).get(), staleEditor = try c.begin(stale,acceptedRaw:edited).get()
        precondition(c.submit(staleEditor.ticket,currentRoute:route(nextEpoch),currentData:wrongMark,
                     intent:.delete(retainedQuote:para)) == .rejected(.stale))
        let d = try action(edited,newRenderer).get(), deleting = try c.begin(d,acceptedRaw:edited).get()
        guard case .proposal(let deleted) = c.submit(deleting.ticket,currentRoute:route(nextEpoch),currentData:edited,
               intent:.delete(retainedQuote:para)) else { preconditionFailure("delete") }
        let remaining = try S.readingRecord(from:deleted)
        precondition(remaining.notes[1] == nil && remaining.notes[0] == old.notes[0] &&
                     remaining.flowPosition == acceptedRecord.flowPosition && deleted == accepted)
        // Historical "灯塔" appears more than once on original page0: no migration/guess.
        let block0 = pages[0].components(separatedBy:"\n\n")[2]
        let off0 = pages[0].range(of:block0)!.lowerBound.utf16Offset(in:pages[0])
        if case .failure(.note) = action(initial,newRenderer,off0,off0,0,block0) {} else { preconditionFailure("ambiguous historical quote") }
        let fixed = Data(String(decoding:initial,as:UTF8.self).replacingOccurrences(of:"\"continuous\":true",with:"\"continuous\":false").utf8)
        if case .failure(.record) = action(fixed,newRenderer) {} else { preconditionFailure("fixed route") }
        if case .failure(.wrongRoute) = c.registerRenderer(route(nextEpoch,UUID())) {} else { preconditionFailure("foreign owner") }
        print("E02_CONTINUOUS_READER_NOTE_RESERVATION_PROPOSAL_ONLY_OK")
    }
}
