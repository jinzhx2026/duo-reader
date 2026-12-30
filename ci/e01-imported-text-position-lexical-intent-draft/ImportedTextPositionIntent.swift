

// Held imported text position-only lexical proposal. Reconstruct in this
// exact file to reuse its private parser/normal form. No storage, root
// issuer, actual live owner, sidecar or commitment. No arbitrary delta.
extension StrictReadingRecordJSON {
    fileprivate static func admittedImportedTextPosition(_ data:Data,count:Int)throws->ReadingRecord {
        // Conservative position-write subset, not the application import limit.
        guard data.count<=(1<<20),count>0,count<=1_000_000 else { throw Failure.resourceLimit }
        let record=try readingRecord(from:data)
        let valid:(Int)->Bool={ (0..<count).contains($0) }
        let indices=(record.extracts ?? []).map(\.index)
        guard record.paragraphCount==count,record.continuous != true,
              record.flowPosition==nil,record.flowPoints==nil,
              valid(record.page),record.bookmarks.allSatisfy(valid),
              record.seen.allSatisfy(valid),record.notes.keys.allSatisfy(valid),
              indices.allSatisfy(valid),Set(indices).count==indices.count
        else { throw Failure.schemaMismatch }
        return record
    }
    private static func importedTopLevelSpans(_ data:Data)throws->(ranges:[Data:Range<Int>],close:Int) {
        var parser=Parser(bytes:Array(data))
        parser.space();try parser.require(0x7B);parser.space()
        var ranges=[Data:Range<Int>]()
        // Strict admission already rejects unknown/duplicate/ambiguous keys.
        while true {
            parser.space()
            let key=try parser.quoted()
            guard ranges[key]==nil else { throw Failure.duplicateMember }
            parser.space();try parser.require(0x3A);parser.space()
            let start=parser.cursor
            _=try parser.value(depth:1)
            ranges[key]=start..<parser.cursor
            parser.space()
            if parser.eat(0x7D) {
                let close=parser.cursor-1
                parser.space()
                guard parser.peek==nil else { throw Failure.malformed }
                return(ranges,close)
            }
            try parser.require(0x2C)
        }
    }
    fileprivate static func importedPositionBytes(_ data:Data,count:Int,target:Int)throws->Data {
        let latest=try admittedImportedTextPosition(data,count:count)
        guard (0..<count).contains(target) else { throw Failure.schemaMismatch }
        if target==latest.page && !latest.seen.isEmpty { return data }
        guard case .object(var expected)=try normalForm(data) else { throw Failure.schemaMismatch }
        let spans=try importedTopLevelSpans(data)
        let originalBytes=Array(data)
        let pageKey=Data("page".utf8),visitedKey=Data("visited".utf8)
        guard let pageRange=spans.ranges[pageKey],expected[pageKey] == .integer(latest.page) else { throw Failure.schemaMismatch }
        var changes=[(range:Range<Int>,replacement:[UInt8])]()
        if target != latest.page {
            changes.append((pageRange,Array(String(target).utf8)))
            expected[pageKey] = .integer(target)
        }
        if latest.seen.isEmpty {
            // Exactly stock VolumeText.keep: mark only the first visit using
            // a fixed single paragraph. Existing nonempty visited bytes never change.
            if let range=spans.ranges[visitedKey] {
                guard expected[visitedKey] == .array([]),range.count>=2,
                      originalBytes[range.lowerBound]==0x5B,originalBytes[range.upperBound-1]==0x5D
                else { throw Failure.schemaMismatch }
                let insert=range.lowerBound+1
                changes.append((insert..<insert,Array(String(target).utf8)))
            } else {
                guard expected[visitedKey]==nil else { throw Failure.schemaMismatch }
                changes.append((spans.close..<spans.close,Array((",\"visited\":["+String(target)+"]").utf8)))
            }
            expected[visitedKey] = .array([.integer(target)])
        }
        var bytes=originalBytes
        for edit in changes.sorted(by:{$0.range.lowerBound>$1.range.lowerBound}) {
            bytes.replaceSubrange(edit.range,with:edit.replacement)
        }
        let output=Data(bytes)
        guard try normalForm(output) == .object(expected) else { throw Failure.lossyRoundTrip }
        let readback=try admittedImportedTextPosition(output,count:count)
        var wanted=latest
        wanted.page=target
        if wanted.seen.isEmpty { wanted.visit(ReadingWindow(count:count,spread:false,anchor:target)) }
        guard readback==wanted else { throw Failure.lossyRoundTrip }
        return output
    }
}

enum ImportedTextPositionIntent {
    enum Kind:Equatable { case textParagraphs, pdf, unsupported }
    struct Current {
        let ownerID:UUID
        let membershipEpoch:UUID
        let positionEpoch:UInt64
        let key:String
        let sourceIdentity:Data
        let sourceRevision:String
        let paragraphCount:Int
        let kind:Kind
        let live:Bool
    }
    struct Pending {
        // A pure value proposal context, NOT a real root-issued bearer.
        fileprivate let current:Current
        fileprivate let page:Int
        fileprivate let seen:Set<Int>
        fileprivate let target:Int
    }
    enum Proposal {
        case noChange(before:Data)
        case changed(before:Data,after:Data,position:Int)
    }
    enum Rejection:Error,Equatable { case invalidContext, staleContext, invalidRecord, stalePosition, invalidTarget }

    // Actual root must capture this at the accepted visible reader event,
    // not remint from a stale callback, with exact live membership/source.
    static func prepare(_ current:Current,admittedData:Data?,target:Int)->Result<Pending,Rejection> {
        guard valid(current) else { return .failure(.invalidContext) }
        guard (0..<current.paragraphCount).contains(target) else { return .failure(.invalidTarget) }
        guard let admittedData,let record=try? StrictReadingRecordJSON.admittedImportedTextPosition(admittedData,count:current.paragraphCount)
        else { return .failure(.invalidRecord) }
        return .success(Pending(current:current,page:record.page,seen:record.seen,target:target))
    }

    // Load the latest strict raw record under real root ownership. Notes,
    // deletions, extracts and other unrelated fields may have changed.
    // Only the independent current position generation/page/visit state must
    // remain exact. The returned before image is required for actual commit
    // compare; caller must enforce one-use and advance position generation
    // after accepted/no-op settlement. No write or readback claimed here.
    static func propose(_ pending:Pending,live current:Current,latestData:Data?)->Result<Proposal,Rejection> {
        guard valid(current),same(pending.current,current) else { return .failure(.staleContext) }
        guard let latestData,let latest=try? StrictReadingRecordJSON.admittedImportedTextPosition(latestData,count:current.paragraphCount)
        else { return .failure(.invalidRecord) }
        guard latest.page==pending.page,latest.seen==pending.seen else { return .failure(.stalePosition) }
        guard let after=try? StrictReadingRecordJSON.importedPositionBytes(latestData,count:current.paragraphCount,target:pending.target)
        else { return .failure(.invalidRecord) }
        if after==latestData { return .success(.noChange(before:latestData)) }
        return .success(.changed(before:latestData,after:after,position:pending.target))
    }
    private static func valid(_ c:Current)->Bool {
        let key=Array(c.key.utf8),prefix=Array("owned.".utf8)
        guard c.live,c.kind == .textParagraphs,c.positionEpoch>0,
              c.paragraphCount>0,c.paragraphCount<=1_000_000,
              key.count==prefix.count+64,key.starts(with:prefix),
              key.dropFirst(prefix.count).allSatisfy({(48...57).contains($0) || (97...102).contains($0)})
        else { return false }
        // Actual CollectionPassages.Source key/revision shape, not a
        // cryptographic file validation. Real owner must hash original first.
        let digest=Array(key.dropFirst(prefix.count))
        let nibble:(UInt8)->UInt8={ $0<=57 ? $0-48 : $0-87 }
        let bytes=Data(stride(from:0,to:64,by:2).map{(nibble(digest[$0])<<4)|nibble(digest[$0+1])})
        return c.sourceIdentity==bytes && c.sourceRevision.utf8.elementsEqual(Array("import-1:".utf8)+digest)
    }
    private static func same(_ a:Current,_ b:Current)->Bool {
        a.ownerID==b.ownerID && a.membershipEpoch==b.membershipEpoch && a.positionEpoch==b.positionEpoch &&
        a.key.utf8.elementsEqual(b.key.utf8) && a.sourceIdentity==b.sourceIdentity &&
        a.sourceRevision.utf8.elementsEqual(b.sourceRevision.utf8) &&
        a.paragraphCount==b.paragraphCount && a.kind==b.kind && a.live==b.live
    }
}
