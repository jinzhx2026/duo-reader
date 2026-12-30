import Foundation
import Glibc

// App-free fixture only: a supplied provenance interval is not rendered geometry.
// Legacy paragraph and optional companion coexist in a private non-production envelope.
@main struct DOCXColdCompanion {
    struct Entry: Codable, Equatable {
        let owner: String
        let revision: String
        let legacy: Int
        var companion: SentenceAnchor.Record?
    }
    struct Envelope: Codable, Equatable {
        let writerPID: Int32
        var invalidationPID: Int32?
        var entries: [Entry]
    }
    enum Failure: Error { case refused }
    static func need(_ ok: Bool) throws { if !ok { throw Failure.refused } }
    static func sha(_ bytes: Data) throws -> String {
        let p=Process(), input=Pipe(), output=Pipe()
        p.executableURL=URL(fileURLWithPath:"/usr/bin/sha256sum")
        p.arguments=[];p.environment=["PATH":"/usr/bin:/bin","LC_ALL":"C"]
        p.standardInput=input;p.standardOutput=output;p.standardError=FileHandle.nullDevice
        try p.run()
        try input.fileHandleForWriting.write(contentsOf:bytes)
        try input.fileHandleForWriting.close()
        let raw=output.fileHandleForReading.readDataToEndOfFile()
        p.waitUntilExit()
        guard p.terminationStatus==0,raw.count==68,
              let str=String(data:raw,encoding:.ascii),str.hasSuffix("  -\n")
        else {throw Failure.refused}
        let digest=String(str.prefix(64))
        try need(digest.utf8.allSatisfy{(48...57).contains($0)||(97...102).contains($0)})
        return digest
    }
    struct Source {
        let spec: ParserAnchorJoin.Contract.Fixture
        let rows: [String]
        let raw: Data
        let url: URL
        let row: Int
        var owner: String {"owned."+spec.archiveDigest}
        func anchor(_ part: [Int]) -> SentenceAnchor.Record {
            .init(version:1,ownedKey:owner,semanticRevision:spec.revision,row:row,
                  start:part[0],end:part[1],point:part[0])
        }
        func result(_ e: Entry, _ part: [Int], mapping: Bool=true) -> SentenceAnchor.Plan {
            guard e.owner==owner,e.revision==spec.revision,e.legacy==row else{return .paragraph(row)}
            return SentenceAnchor.plan(rows:rows,originalPart:(row,part[0],part[1]),
                ownedKey:owner,semanticRevision:spec.revision,legacy:e.legacy,citation:nil,
                exactMappingVerified:mapping,record:e.companion)
        }
    }
    static func main() throws {
        let args=CommandLine.arguments
        try need(args.count==4 && ["write","invalidate","observe"].contains(args[1]))
        let root=URL(fileURLWithPath:args[2],isDirectory:true)
        let contract=try JSONDecoder().decode(ParserAnchorJoin.Contract.self,
            from:Data(contentsOf:root.appendingPathComponent("contract.json")))
        try need(contract.row==10 && contract.fixtures.map(\.name)==["HarborAnchorSentence","HarborAnchorLongControl"])
        var sources:[Source]=[]
        for f in contract.fixtures {
            let url=root.appendingPathComponent(f.name+".docx"),raw=try Data(contentsOf:url)
            try need(try sha(raw)==f.archiveDigest)
            let direct=try ImportedBook.open(url),snapshot=try ImportedBook.openSnapshot(raw,named:url)
            let frame=ParserAnchorJoin.framed(direct.paragraphs)
            try need(direct.paragraphs.count==29 && direct.wordHeadings==[0:1,2:2])
            try need(try sha(frame)==f.revision && frame==Data(contentsOf:root.appendingPathComponent(f.name+".frame")))
            try need(ParserAnchorJoin.framed(snapshot.paragraphs)==frame && snapshot.wordHeadings==direct.wordHeadings)
            try need(f.a.count==2 && f.b.count==2 && f.a[0]>=0 && f.a[0]<f.a[1] && f.a[1]<=f.b[0] && f.b[0]<f.b[1])
            let bytes=Array(direct.paragraphs[contract.row].utf8)
            try need(f.b[1]<=bytes.count)
            for part in [f.a,f.b] {
                try need(ParserAnchorJoin.unique(bytes,Array(bytes[part[0]..<part[1]]))==part[0])
            }
            sources.append(Source(spec:f,rows:direct.paragraphs,raw:raw,url:url,row:contract.row))
        }
        try need(sources[0].owner != sources[1].owner && sources[0].spec.revision != sources[1].spec.revision)
        let file=try IsolatedRecordFile(path:args[3]), pid=getpid()
        let encoder=JSONEncoder();encoder.outputFormatting=[.sortedKeys]
        func encode(_ v: Envelope)throws -> Data {try encoder.encode(v)}
        func decode(_ image: IsolatedRecordFile.Image)throws -> Envelope {
            let e=try JSONDecoder().decode(Envelope.self,from:image.raw)
            try need(e.entries.count==2)
            for (s,x) in zip(sources,e.entries) {
                try need(x.owner==s.owner && x.revision==s.spec.revision && x.legacy==s.row)
            }
            return e
        }
        var checks=0
        func check(_ ok: Bool)throws {try need(ok);checks+=1}
        if args[1]=="write" {
            var e=Envelope(writerPID:pid,invalidationPID:nil,entries:sources.map{
                .init(owner:$0.owner,revision:$0.spec.revision,legacy:$0.row,companion:nil)
            })
            let legacy=try file.seedFixture(encode(e))
            for (s,x) in zip(sources,try decode(legacy).entries) {
                try check(s.result(x,s.spec.a) == .paragraph(s.row))
            }
            for i in sources.indices {e.entries[i].companion=sources[i].anchor(sources[i].spec.a)}
            let a=try file.publish(expected:legacy,replacement:encode(e))
            for (s,x) in zip(sources,try decode(a).entries) {
                try check(s.result(x,s.spec.a) == .exact(s.anchor(s.spec.a)))
            }
            for i in sources.indices {e.entries[i].companion=sources[i].anchor(sources[i].spec.b)}
            let b=try file.publish(expected:a,replacement:encode(e))
            for (s,x) in zip(sources,try decode(b).entries) {
                try check(s.result(x,s.spec.b) == .exact(s.anchor(s.spec.b)))
                try check(s.result(x,s.spec.a) == .paragraph(s.row))
            }
            try check(try file.readCurrent()==b)
            try need(checks==9)
            print("DOCX_COLD_COMPANION_WRITE_OK 9")
        } else if args[1]=="invalidate" {
            let image=try file.readCurrent()
            var e=try decode(image)
            try check(e.writerPID>0 && e.writerPID != pid && e.invalidationPID==nil)
            for (s,x) in zip(sources,e.entries) {
                try check(s.result(x,s.spec.b) == .exact(s.anchor(s.spec.b)))
                try check(s.result(x,s.spec.a) == .paragraph(s.row))
                try check(s.result(x,s.spec.b,mapping:false) == .paragraph(s.row))
            }
            try check(sources[0].result(e.entries[1],sources[0].spec.b) == .paragraph(sources[0].row))
            // A synthetic explicit movement event with unavailable precise mapping.
            // Never convert initial layout failure into this event in a real renderer.
            let preserved=e.entries[1]
            e.entries[0].companion=nil
            e.invalidationPID=pid
            let after=try file.publish(expected:image,replacement:encode(e))
            let current=try decode(after)
            try check(current.entries[0].legacy==sources[0].row && current.entries[0].companion==nil)
            try check(current.entries[1]==preserved)
            try check(try file.readCurrent()==after)
            try need(checks==11)
            print("DOCX_COLD_COMPANION_INVALIDATE_OK 11")
        } else {
            let before=try file.readCurrent(), e=try decode(before)
            try check(e.writerPID>0 && e.writerPID != pid && e.invalidationPID != nil && e.invalidationPID != pid && e.invalidationPID != e.writerPID)
            try check(e.entries[0].companion==nil && sources[0].result(e.entries[0],sources[0].spec.b) == .paragraph(sources[0].row))
            try check(sources[1].result(e.entries[1],sources[1].spec.b) == .exact(sources[1].anchor(sources[1].spec.b)))
            try check(sources[1].result(e.entries[1],sources[1].spec.a) == .paragraph(sources[1].row))
            try check(try file.readCurrent()==before)
            try need(checks==5)
            print("DOCX_COLD_COMPANION_OBSERVE_OK 5")
        }
        for s in sources {try need(try Data(contentsOf:s.url)==s.raw && sha(s.raw)==s.spec.archiveDigest)}
    }
}
