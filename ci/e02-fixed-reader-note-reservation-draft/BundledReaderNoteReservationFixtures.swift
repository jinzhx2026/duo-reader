import Foundation

@main struct BundledReaderNoteReservationFixtures {
    typealias R = BundledReaderNoteReservation
    static func bytes(_ s: String) -> Data { Data(s.utf8) }
    @MainActor static func main() throws {
        let owner = UUID(), session = UUID(), edition = UUID()
        let source = LibraryText.harbor
        let generation = UUID()
        func route(_ page:Int=0, _ epoch:UUID?=nil, _ compact:Bool=false,
                   _ who:UUID?=nil, _ book:String="reader.sample.mist") -> R.Route {
            R.Route(owner:who ?? owner,session:session,edition:edition,key:book,
                    pages:source.pages,subjects:source.subjects,page:page,compact:compact,
                    rendererGeneration:epoch ?? generation)
        }
        let first = source.pages[0].components(separatedBy:"\n\n")[1]
        let second = source.pages[0].components(separatedBy:"\n\n")[2]
        let oldQuote = "收信的地址却是一座早已停用的灯塔。"
        let blank = bytes(#"{"page":0,"bookmarks":[1],"visited":[0], "annotations" : {"1":{"text":"兄弟","important":true,"quote":"保留","subject":"s"}}}"#)
        let legacy = bytes(#"{"page":0,"bookmarks":[1],"visited":[0], "annotations" : {"0":{"text":"旧","important":false,"quote":"收信的地址却是一座早已停用的灯塔。","subject":"灯塔"} , "1":{"text":"兄弟","important":true,"quote":"保留","subject":"s"}}}"#)
        let machine = R(owner:owner,session:session)
        let renderer = try machine.registerRenderer(route()).get()
        let actionA = try machine.designateAction(renderer,blockIndex:0,offered:first).get()
        let actionB = try machine.designateAction(renderer,blockIndex:1,offered:second).get()
        if case .failure(.stale) = machine.begin(actionA,openingData:blank) {} else { preconditionFailure("old action") }
        let open = try machine.begin(actionB,openingData:blank).get()
        precondition(open.initial == nil && open.quote == second)
        guard case .proposal(let inserted) = machine.submit(open.ticket,currentRoute:route(),currentData:blank,
                              intent:.save(text:" 新批注 ",important:true,retainedQuote:second)) else { preconditionFailure("create") }
        let created = try StrictReadingRecordJSON.readingRecord(from:inserted)
        precondition(created.notes[0]?.quote == second && created.notes[0]?.text == "新批注" && created.notes[0]?.important == true)
        precondition(String(decoding:inserted,as:UTF8.self).contains(#""1":{"text":"兄弟","important":true,"quote":"保留","subject":"s"}"#))
        precondition(machine.submit(open.ticket,currentRoute:route(),currentData:blank,intent:.delete(retainedQuote:second)) == .rejected(.stale))
        let wrong = try machine.designateAction(renderer,blockIndex:0,offered:first).get()
        if case .failure(.note) = machine.begin(wrong,openingData:legacy) {} else { preconditionFailure("wrong block") }
        let editAction = try machine.designateAction(renderer,blockIndex:1,offered:second).get()
        let editing = try machine.begin(editAction,openingData:legacy).get()
        precondition(editing.quote == oldQuote && editing.initial?.quote == oldQuote)
        precondition(machine.submit(editing.ticket,currentRoute:route(),currentData:legacy,
                       intent:.save(text:"改",important:true,retainedQuote:second)) == .rejected(.literal))
        let a3 = try machine.designateAction(renderer,blockIndex:1,offered:second).get()
        let o3 = try machine.begin(a3,openingData:legacy).get()
        machine.cancel(editing.ticket) // cannot cancel newer editor
        guard case .proposal(let edited) = machine.submit(o3.ticket,currentRoute:route(),currentData:legacy,
                        intent:.save(text:"改",important:true,retainedQuote:oldQuote)) else { preconditionFailure("edit") }
        let changed = try StrictReadingRecordJSON.readingRecord(from:edited)
        precondition(changed.notes[0]?.quote == oldQuote && changed.notes[0]?.subject == "灯塔" && changed.notes[0]?.text == "改")
        let d = try machine.designateAction(renderer,blockIndex:1,offered:second).get()
        let deleting = try machine.begin(d,openingData:edited).get()
        guard case .proposal(let deleted) = machine.submit(deleting.ticket,currentRoute:route(),currentData:edited,
                            intent:.delete(retainedQuote:oldQuote)) else { preconditionFailure("delete") }
        let remaining = try StrictReadingRecordJSON.readingRecord(from:deleted)
        precondition(remaining.notes[0] == nil && remaining.notes[1] == created.notes[1])
        let stale = try machine.designateAction(renderer,blockIndex:1,offered:second).get()
        let staleOpen = try machine.begin(stale,openingData:legacy).get()
        precondition(machine.submit(staleOpen.ticket,currentRoute:route(),currentData:edited,
                                 intent:.delete(retainedQuote:oldQuote)) == .rejected(.stale))
        let next = try machine.designateAction(renderer,blockIndex:1,offered:second).get()
        let staleRenderer = try machine.begin(next,openingData:legacy).get()
        let epoch = UUID()
        let newRenderer = try machine.registerRenderer(route(0,epoch)).get()
        machine.revokeRenderer(renderer)
        precondition(machine.submit(staleRenderer.ticket,currentRoute:route(),currentData:legacy,
                                    intent:.delete(retainedQuote:oldQuote)) == .rejected(.stale))
        if case .failure(.stale) = machine.designateAction(renderer,blockIndex:1,offered:second) {} else { preconditionFailure("old renderer") }
        if case .failure(.literal) = machine.designateAction(newRenderer,blockIndex:1,offered:first) {} else { preconditionFailure("wrong literal") }
        if case .failure(.wrongRoute) = machine.registerRenderer(route(0,epoch,false,UUID())) {} else { preconditionFailure("wrong owner") }
        let last = try machine.designateAction(newRenderer,blockIndex:1,offered:second).get()
        let current = try machine.begin(last,openingData:legacy).get()
        precondition(machine.submit(current.ticket,currentRoute:route(1,epoch),currentData:legacy,
                                    intent:.delete(retainedQuote:oldQuote)) == .rejected(.stale))
        let clean = try machine.designateAction(newRenderer,blockIndex:1,offered:second).get()
        let unchanged = try machine.begin(clean,openingData:legacy).get()
        precondition(machine.submit(unchanged.ticket,currentRoute:route(0,epoch),currentData:legacy,
                            intent:.save(text:"旧",important:false,retainedQuote:oldQuote)) == .unchanged)
        let gone = try machine.designateAction(newRenderer,blockIndex:1,offered:second).get()
        machine.cancelAction(gone)
        if case .failure(.stale) = machine.begin(gone,openingData:legacy) {} else { preconditionFailure("cancelled action") }
        print("DUO_FIXED_READER_NOTE_RESERVATION_LEXICAL_FIXTURE_OK")
    }
}
