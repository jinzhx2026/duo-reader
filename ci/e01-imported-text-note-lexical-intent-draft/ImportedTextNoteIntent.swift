

// Held E01 imported note-only lexical complement to the passed position
// proposal. Same-file use of strict parser; no root issuer, store, arbitrary
// mutation closure, new note, quote replacement, sidecar or commit.
extension StrictReadingRecordJSON {
    fileprivate static func admittedImportedNote(_ data:Data,count:Int)throws->ReadingRecord {
        guard data.count<=(1<<20),count>0,count<=1_000_000 else { throw Failure.resourceLimit }
        let record=try readingRecord(from:data)
        let valid:(Int)->Bool={ (0..<count).contains($0) }
        let indices=(record.extracts ?? []).map(\.index)
        // Note-only does not interpret or change any flow fields. Preserve
        // their exact already strict admitted bytes, without claiming flow validity.
        guard record.paragraphCount==count,valid(record.page),record.bookmarks.allSatisfy(valid),
              record.seen.allSatisfy(valid),record.notes.keys.allSatisfy(valid),
              indices.allSatisfy(valid),Set(indices).count==indices.count else { throw Failure.schemaMismatch }
        return record
    }
    private struct ImportedNoteMember {
        let key:Data
        let keyStart:Int
        let valueRange:Range<Int>
        let previousComma:Int?
        let followingComma:Int?
        func removal()throws->Range<Int> {
            if let followingComma { return keyStart..<(followingComma+1) }
            if let previousComma { return previousComma..<valueRange.upperBound }
            throw Failure.schemaMismatch
        }
    }
    private struct ImportedNoteObject {
        let members:[ImportedNoteMember]
        let end:Int
        func member(_ key:Data)throws->ImportedNoteMember {
            let matches=members.filter{$0.key==key}
            guard matches.count==1,let first=matches.first else { throw Failure.schemaMismatch }
            return first
        }
    }
    private static func importedNoteObject(_ bytes:[UInt8],start:Int)throws->ImportedNoteObject {
        var p=Parser(bytes:bytes);p.cursor=start
        p.space();try p.require(0x7B);p.space()
        var members=[ImportedNoteMember]()
        if p.eat(0x7D) { return ImportedNoteObject(members:members,end:p.cursor) }
        var previous:Int?
        while true {
            p.space()
            let keyStart=p.cursor,key=try p.quoted()
            p.space();try p.require(0x3A);p.space()
            let begin=p.cursor
            _=try p.value(depth:1)
            let end=p.cursor
            p.space()
            if p.eat(0x7D) {
                members.append(ImportedNoteMember(key:key,keyStart:keyStart,valueRange:begin..<end,
                                                   previousComma:previous,followingComma:nil))
                return ImportedNoteObject(members:members,end:p.cursor)
            }
            let comma=p.cursor
            try p.require(0x2C)
            members.append(ImportedNoteMember(key:key,keyStart:keyStart,valueRange:begin..<end,
                                               previousComma:previous,followingComma:comma))
            previous=comma
        }
    }
    fileprivate enum ImportedNoteMutation {
        case personal(ExistingNoteEditorIntent.PersonalFields)
        case delete
    }
    fileprivate static func importedNoteBytes(_ data:Data,count:Int,target:Int,old:ReadingAnnotation,
                                               mutation:ImportedNoteMutation)throws->Data {
        let before=try admittedImportedNote(data,count:count)
        guard let latest=before.notes[target],ExistingNoteEditorIntent.noteExact(old,latest),
              case .object(var expected)=try normalForm(data)
        else { throw Failure.schemaMismatch }
        let annotationsKey=Data("annotations".utf8),noteKey=Data(String(target).utf8)
        guard case .object(var notes)?=expected[annotationsKey],
              case .object(var fields)?=notes[noteKey]
        else { throw Failure.schemaMismatch }
        let bytes=Array(data),root=try importedNoteObject(bytes,start:0)
        let annotations=try root.member(annotationsKey),dict=try importedNoteObject(bytes,start:annotations.valueRange.lowerBound)
        guard dict.end==annotations.valueRange.upperBound,dict.members.count==notes.count else { throw Failure.schemaMismatch }
        let noteMember=try dict.member(noteKey)
        var edits=[(range:Range<Int>,replacement:[UInt8])]()
        switch mutation {
        case .personal(let personal):
            let note=try importedNoteObject(bytes,start:noteMember.valueRange.lowerBound)
            guard note.end==noteMember.valueRange.upperBound else { throw Failure.schemaMismatch }
            let textKey=Data("text".utf8),importantKey=Data("important".utf8)
            guard fields[textKey] == .string(Data(old.text.utf8)),fields[importantKey] == .boolean(old.important)
            else { throw Failure.schemaMismatch }
            if !personal.text.utf8.elementsEqual(old.text.utf8) {
                let frame=try note.member(textKey)
                let replacement=try JSONEncoder().encode(personal.text)
                edits.append((frame.valueRange,Array(replacement)))
                fields[textKey] = .string(Data(personal.text.utf8))
            }
            if personal.important != old.important {
                let frame=try note.member(importantKey)
                edits.append((frame.valueRange,Array((personal.important ? "true" : "false").utf8)))
                fields[importantKey] = .boolean(personal.important)
            }
            guard !edits.isEmpty else { return data }
            notes[noteKey] = .object(fields)
            expected[annotationsKey] = .object(notes)
        case .delete:
            notes.removeValue(forKey:noteKey)
            if notes.isEmpty {
                // Stock ReadingRecord.annotate deletion drops optional
                // annotations field once no notes remain, not an empty record.
                edits.append((try annotations.removal(),[]))
                expected.removeValue(forKey:annotationsKey)
            } else {
                edits.append((try noteMember.removal(),[]))
                expected[annotationsKey] = .object(notes)
            }
        }
        var output=bytes
        for edit in edits.sorted(by:{$0.range.lowerBound>$1.range.lowerBound}) {
            output.replaceSubrange(edit.range,with:edit.replacement)
        }
        let changed=Data(output)
        guard try normalForm(changed) == .object(expected) else { throw Failure.lossyRoundTrip }
        let decoded=try admittedImportedNote(changed,count:count)
        guard decoded.page==before.page,decoded.seen==before.seen,
              decoded.flowPosition==before.flowPosition,decoded.flowPoints==before.flowPoints,
              decoded.continuous==before.continuous,decoded.bookmarks==before.bookmarks,
              decoded.extracts==before.extracts else { throw Failure.lossyRoundTrip }
        switch mutation {
        case .personal(let personal):
            guard let note=decoded.notes[target],note.text.utf8.elementsEqual(personal.text.utf8),
                  note.important==personal.important,note.quote.utf8.elementsEqual(old.quote.utf8)
            else { throw Failure.lossyRoundTrip }
        case .delete:
            guard decoded.notes[target]==nil else { throw Failure.lossyRoundTrip }
        }
        return changed
    }
}

enum ImportedTextNoteIntent {
    struct Current {
        let ownerID:UUID
        let membershipEpoch:UUID
        let editorGeneration:UInt64
        let key:String
        let sourceIdentity:Data
        let sourceRevision:String
        let paragraphCount:Int
        let target:Int
        let sourceParagraph:String
        let kind:ImportedTextPositionIntent.Kind
        let live:Bool
    }
    struct Pending {
        fileprivate let current:Current
        fileprivate let old:ReadingAnnotation
        fileprivate let opened:ExistingNoteEditorIntent.Opened
    }
    enum Command {
        case personal(text:String,important:Bool)
        case deleteExplicitly
    }
    enum Proposal {
        case noChange(before:Data)
        case changed(before:Data,after:Data,target:Int)
    }
    enum Rejection:Error,Equatable { case invalidContext, staleContext, invalidRecord, staleNote, invalidSource, explicitDeleteRequired }

    // Actual root supplies already verified exact live source/owner/editor
    // lifetime and fresh raw. This is only a copyable value proposal context.
    static func prepare(_ current:Current,admittedData:Data?)->Result<Pending,Rejection> {
        guard valid(current) else { return .failure(.invalidContext) }
        guard let admittedData,let record=try? StrictReadingRecordJSON.admittedImportedNote(admittedData,count:current.paragraphCount)
        else { return .failure(.invalidRecord) }
        guard let old=record.notes[current.target] else { return .failure(.staleNote) }
        guard case .success(let opened)=ExistingNoteEditorIntent.begin(editor(current,old))
        else { return .failure(.invalidSource) }
        return .success(Pending(current:current,old:old,opened:opened))
    }
    static func propose(_ pending:Pending,live current:Current,latestData:Data?,command:Command)->Result<Proposal,Rejection> {
        guard valid(current),same(pending.current,current) else { return .failure(.staleContext) }
        guard let latestData,let record=try? StrictReadingRecordJSON.admittedImportedNote(latestData,count:current.paragraphCount)
        else { return .failure(.invalidRecord) }
        guard let note=record.notes[current.target],ExistingNoteEditorIntent.noteExact(pending.old,note)
        else { return .failure(.staleNote) }
        let liveEditor=editor(current,note)
        let mutation:StrictReadingRecordJSON.ImportedNoteMutation
        switch command {
        case let .personal(text,important):
            switch ExistingNoteEditorIntent.propose(pending.opened,live:liveEditor,choice:.retainOpened,text:text,important:important) {
            case .success(.unchanged):return .success(.noChange(before:latestData))
            case let .success(.personalOnly(expected,fields)):
                guard ExistingNoteEditorIntent.noteExact(expected,note) else { return .failure(.staleNote) }
                mutation = .personal(fields)
            case .failure(.deletionRequiresExplicitAction):return .failure(.explicitDeleteRequired)
            default:return .failure(.invalidSource)
            }
        case .deleteExplicitly:
            guard case .success(.unchanged)=ExistingNoteEditorIntent.propose(pending.opened,live:liveEditor,
                choice:.retainOpened,text:note.text,important:note.important)
            else { return .failure(.invalidSource) }
            mutation = .delete
        }
        guard let after=try? StrictReadingRecordJSON.importedNoteBytes(latestData,count:current.paragraphCount,
                                                                     target:current.target,old:pending.old,mutation:mutation)
        else { return .failure(.invalidRecord) }
        if after==latestData { return .success(.noChange(before:latestData)) }
        return .success(.changed(before:latestData,after:after,target:current.target))
    }
    private static func editor(_ c:Current,_ note:ReadingAnnotation)->ExistingNoteEditorIntent.Current {
        .init(owner:c.ownerID,generation:c.editorGeneration,key:c.key,page:c.target,sourceIdentity:c.sourceIdentity,
              sourceText:c.sourceParagraph,sourceRevision:c.sourceRevision,note:note)
    }
    private static func valid(_ c:Current)->Bool {
        let key=Array(c.key.utf8),prefix=Array("owned.".utf8)
        guard c.live,c.kind == .textParagraphs,c.editorGeneration>0,c.paragraphCount>0,c.paragraphCount<=1_000_000,
              (0..<c.paragraphCount).contains(c.target),c.sourceParagraph.utf8.count<=65536,
              key.count==prefix.count+64,key.starts(with:prefix),
              key.dropFirst(prefix.count).allSatisfy({(48...57).contains($0) || (97...102).contains($0)})
        else { return false }
        let digest=Array(key.dropFirst(prefix.count))
        let nibble:(UInt8)->UInt8={ $0<=57 ? $0-48 : $0-87 }
        let bytes=Data(stride(from:0,to:64,by:2).map{(nibble(digest[$0])<<4)|nibble(digest[$0+1])})
        return c.sourceIdentity==bytes && c.sourceRevision.utf8.elementsEqual(Array("import-1:".utf8)+digest)
    }
    private static func same(_ a:Current,_ b:Current)->Bool {
        a.ownerID==b.ownerID && a.membershipEpoch==b.membershipEpoch && a.editorGeneration==b.editorGeneration &&
        a.key.utf8.elementsEqual(b.key.utf8) && a.sourceIdentity==b.sourceIdentity &&
        a.sourceRevision.utf8.elementsEqual(b.sourceRevision.utf8) && a.paragraphCount==b.paragraphCount &&
        a.target==b.target && a.sourceParagraph.utf8.elementsEqual(b.sourceParagraph.utf8) && a.kind==b.kind && a.live==b.live
    }
}
