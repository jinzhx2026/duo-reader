import Foundation

@main struct ImportedTextFixtureWriterChecks {
    typealias W=ImportedTextFixtureWriter
    static func fail(_ label:String)->Never {
        print("E01_IMPORTED_WRITER_FAIL code="+label)
        fatalError("bounded isolated fixture")
    }
    @MainActor static func main()throws {
        let suite="duo.e01.fixture."+UUID().uuidString
        guard let defaults=UserDefaults(suiteName:suite),
              defaults.persistentDomain(forName:suite)==nil else { fail("suite") }
        defer{defaults.removePersistentDomain(forName:suite)}
        let key="owned."+String(repeating:"a",count:64),side=key+".paragraph"
        let identity=Data(repeating:0xaa,count:32),revision="import-1:"+String(repeating:"a",count:64)
        let raw=Data(#"{"page":0,"bookmarks":[2],"paragraphCount":3,"visited":[0],"annotations":{"1":{"text":"A","important":true,"quote":"第二句。","capturedRevision":"\#(revision)"},"2":{"text":"C","important":false,"quote":"第三句。","capturedRevision":"\#(revision)"}}}"#.utf8)
        defaults.setPersistentDomain([key:raw,side:0],forName:suite)
        guard let w=W(suite:suite,key:key,digest:identity,revision:revision,count:3,
                      paragraphs:[1:"前句。第二句。后句。",2:"第三句。"]) else { fail("init") }
        func exact(_ bytes:Data,_ page:Int)->Bool {
            guard let d=defaults.persistentDomain(forName:suite) else { return false }
            return d[key] as? Data==bytes && (d[side] as? NSNumber)?.intValue==page
        }
        func record()->ReadingRecord {
            guard let d=defaults.persistentDomain(forName:suite),let data=d[key] as? Data,
                  let r=try? StrictReadingRecordJSON.readingRecord(from:data) else { fail("record") }
            return r
        }
        guard w.fixtureNestedEntryIsRejected(),
              let oldPosition=w.issuePosition(2),let to1=w.issuePosition(1),
              let oldNote=w.issueNote(1),let noteB=w.issueNote(1),let other=w.issueNote(2),
              w.settlePosition(to1) == .readbackACK,
              let to0=w.issuePosition(0),w.settlePosition(to0) == .readbackACK,
              exact(raw,0),w.settlePosition(oldPosition) == .rejected,
              w.settlePosition(to1) == .rejected,
              w.primarySets==2,w.sidecarSets==2 else { fail("positionABA") }
        guard w.settleNote(noteB,command:.personal(text:"B",important:true)) == .readbackACK,
              let restore=w.issueNote(1),w.settleNote(restore,command:.personal(text:"A",important:true)) == .readbackACK,
              exact(raw,0),w.settleNote(oldNote,command:.deleteExplicitly) == .rejected,
              w.primarySets==4,w.sidecarSets==2 else { fail("noteABA") }
        // Both independent epochs survive the other target's actual writes.
        guard let move=w.issuePosition(2),let target=w.issueNote(1),
              w.settleNote(other,command:.personal(text:"D",important:false)) == .readbackACK,
              w.settlePosition(move) == .readbackACK,
              w.settleNote(target,command:.deleteExplicitly) == .readbackACK,
              record().page==2,record().notes[1]==nil,record().notes[2]?.text=="D",
              record().seen==[0],w.primarySets==7,w.sidecarSets==3 else { fail("independent") }
        // A no-change action consumes itself, produces no write and does
        // not advance the independent mutation epoch.
        guard let noop=w.issuePosition(2),let move1=w.issuePosition(1),
              w.settlePosition(noop) == .noChange,w.settlePosition(noop) == .rejected,
              w.settlePosition(move1) == .readbackACK,w.primarySets==8,w.sidecarSets==4 else { fail("noop") }
        guard let retired=w.issuePosition(0),let retiredNote=w.issueNote(2),
              w.retire(),w.issuePosition(0)==nil,w.reopenFixture(),
              w.settlePosition(retired) == .rejected,
              w.settleNote(retiredNote,command:.deleteExplicitly) == .rejected,
              w.primarySets==8,w.sidecarSets==4 else { fail("lifetime") }
        // Wrong side type/mismatch is not repaired by a new request.
        guard let pending=w.issuePosition(0),let oldData=defaults.persistentDomain(forName:suite)?[key] as? Data else { fail("pending") }
        defaults.set("1",forKey:side)
        guard w.settlePosition(pending) == .hold,w.issuePosition(0)==nil,
              defaults.persistentDomain(forName:suite)?[key] as? Data==oldData,
              defaults.persistentDomain(forName:suite)?[side] as? String=="1",
              w.primarySets==8,w.sidecarSets==4 else { fail("hold") }
        // Restoring external bytes cannot clear the in-process uncertainty.
        defaults.set(1,forKey:side)
        guard w.issuePosition(0)==nil,w.retire(),!w.reopenFixture(),
              exact(oldData,1),w.primarySets==8,w.sidecarSets==4 else { fail("noRetry") }
        print("E01_IMPORTED_TEXT_FIXTURE_WRITER_EPOCHS_OK")
    }
}
