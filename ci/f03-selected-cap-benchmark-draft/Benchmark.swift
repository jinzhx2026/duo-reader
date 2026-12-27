import Foundation
import CryptoKit
import SQLite3

// Synthetic fixture, same source parser adapter in both actual worker builds.
// No user library, device, app, UI or real format parser measurement.
@main
enum SelectedCapBenchmark {
    static let booksCount = 169
    static let rowsPerBook = 128
    static let totalRows = booksCount * rowsPerBook
    static let targetBook = 168
    static let tailRow = 127
    static let hitRow = 117
    static let hit = "OrbitLanternAcrossTheReef"
    static let tail = "OrbitLanternTailWitnessUnique"
    static let miss = "NoSuchF03BenchmarkToken"
    struct Corpus {
        let sources: [String: CollectionPassages.Source]
        let texts: [String: Data]
        let target: CollectionPassages.Source
        let bytes: Int
    }
    static func require(_ yes: @autoclosure () -> Bool, _ label: String) throws {
        if !yes() { throw PassageIndex.Failure.database("benchmark invariant: "+label) }
    }
    static func digest(_ b: Data) -> String {
        SHA256.hash(data: b).map { String(format: "%02x", $0) }.joined()
    }
    static func paragraph(_ n: Int, _ i: Int) -> String {
        let marker = n == targetBook && i == hitRow ? "雾灯 "+hit :
            (n == targetBook && i == tailRow ? "雾尾 "+tail : "波光")
        return "航行手记第\(n)册第\(i)段。\(marker)。渡船绕过岛屿，海鸟在码头边低飞。The tide turns near the northern pier."
    }
    static func corpus(_ root: URL, create: Bool) throws -> Corpus {
        var s: [String: CollectionPassages.Source] = [:]
        var t: [String: Data] = [:]
        var target: CollectionPassages.Source?
        if create { try require(tryEmpty(root), "fresh seed folder") }
        for n in 0..<booksCount {
            let text = (0..<rowsPerBook).map { paragraph(n, $0) }.joined(separator: "\n")
            let b = Data(text.utf8)
            let id = digest(b)
            let url = root.appendingPathComponent(id+".txt",isDirectory:false)
            let source = CollectionPassages.Source(digest:id,file:url)
            try require(s[source.key] == nil && t[source.key] == nil, "distinct corpus digests")
            if create { try b.write(to:url,options:.withoutOverwriting) }
            s[source.key] = source; t[source.key] = b
            if n == targetBook { target = source }
        }
        guard let target else { throw PassageIndex.Failure.invalidInput }
        let bytes = t.values.reduce(0) { $0+$1.count }
        try require(s.count == booksCount && bytes == 2757745, "exact synthetic corpus")
        return Corpus(sources:s,texts:t,target:target,bytes:bytes)
    }
    static func tryEmpty(_ root: URL) -> Bool {
        (try? FileManager.default.contentsOfDirectory(atPath:root.path).isEmpty) == true
    }
    static func verifyOriginals(_ c: Corpus, root: URL) throws {
        let expected = Set(c.sources.values.map { $0.file.lastPathComponent })
        let children = try FileManager.default.contentsOfDirectory(atPath:root.path)
        try require(Set(children) == expected.union(["PassageCache"]), "exact scratch corpus inventory")
        for (key, source) in c.sources {
            let info = try source.file.resourceValues(forKeys:[.isRegularFileKey,.isSymbolicLinkKey])
            let b = try Data(contentsOf:source.file)
            try require(info.isRegularFile == true && info.isSymbolicLink != true &&
                        b == c.texts[key] && digest(b) == source.digest, "original source unchanged")
        }
    }
    static func main() async throws {
        let args=CommandLine.arguments
        try require(args.count==3 && ["legacy","selected"].contains(args[1]),"variant and disposable root")
        let variant=args[1], selected=variant=="selected"
        let root=URL(fileURLWithPath:args[2],isDirectory:true).standardizedFileURL
        let c=try corpus(root,create:true)
        let ordered=c.sources.values.sorted { $0.key < $1.key }
        let a=ordered[0], b=ordered[1], z=ordered.last!
        let healthy=Dictionary(uniqueKeysWithValues:ordered.dropFirst().map { ($0.key,$0) })
        let worker=CollectionPassages()
        let failures=try await worker.reconcile(root:root,books:healthy)
        try require(failures==0,"168 source reconciliation")
        for source in ordered {
            let expected=source.key==a.key ? 0 : 1
            try require(ImportedBook.count(source.file)==(selected ? 0:expected) &&
              ImportedBook.snapshotCount(source.file)==(selected ? expected:0),"actual parser setup counters")
        }
        let db=try PassageIndex(file:CollectionPassages.database(root))
        func lines(_ source: CollectionPassages.Source) -> [String] {
            String(data:c.texts[source.key]!,encoding:.utf8)!.split(separator:"\n").map(String.init)
        }
        func verify(_ matches:[CollectionPassages.Match],_ source:CollectionPassages.Source,_ phrase:String,_ count:Int) throws {
            try require(matches.count==count,"exact result count")
            let original=lines(source)
            for (i,m) in matches.enumerated() {
                let body=original[i],range=(body as NSString).range(of:phrase,options:.literal)
                try require(m.hit.book==source.key && m.hit.revision==source.revision && m.hit.paragraph==i &&
                  m.text==body && m.phrase==phrase && range.location != NSNotFound && m.hit.selection==range,
                  "exact source/original literal UTF16")
            }
        }
        var results:[String:[Int]]=[:], times:[String:[UInt64]]=[:]
        func query(_ label:String,_ phrase:String,_ scope:[String:CollectionPassages.Source],_ expected:CollectionPassages.Source,_ count:Int,_ unavailable:Int) async throws {
            var samples:[UInt64]=[]
            for _ in 0..<5 {
                let start=DispatchTime.now().uptimeNanoseconds
                let r=try await worker.search(phrase,root:root,sources:scope)
                let end=DispatchTime.now().uptimeNanoseconds
                try require(end>start && r.1==unavailable,"actual query timing/unavailable")
                try verify(r.0,expected,phrase,count);samples.append(end-start)
            }
            results[label]=[count,unavailable];times[label]=samples
        }
        for (label,phrase) in [("long","The tide"),("short","渡船")] {
            try await query("healthy-"+label,phrase,healthy,b,100,0)
        }
        // Insert exact earlier derived rows, without giving the actor a source witness.
        try db.replace(book:a.key,revision:a.revision,paragraphs:lines(a))
        let before=try db.snapshots()
        try require(Set(before.keys)==Set(c.sources.keys) && before.values.allSatisfy { $0.rows==128 && $0.contiguous },"complete exact workload")
        for (label,phrase) in [("long","The tide"),("short","渡船")] {
            let raw=try db.find(phrase)
            try require(raw.count==100 && raw.enumerated().allSatisfy { $0.element.book==a.key && $0.element.paragraph==$0.offset },"actual earlier cache spends raw cap")
            try await query("invalid-"+label,phrase,c.sources,b,selected ? 100:0,1)
            try await query("selected-"+label,phrase,[z.key:z],z,selected ? 100:0,0)
        }
        let excluded=lines(a)[0].components(separatedBy:"。")[0]
        let rawExcluded=try db.find(excluded)
        try require(rawExcluded.count==1 && rawExcluded[0].book==a.key && rawExcluded[0].paragraph==0,"actual positive excluded-only raw match")
        try await query("excluded-only",excluded,c.sources,b,0,1)
        let after=try db.snapshots()
        try require(Set(after.keys)==Set(before.keys),"cache inventory unchanged")
        for source in ordered {
            try require(after[source.key]?.revision==source.revision && after[source.key]?.rows==128 &&
              after[source.key]?.contiguous==true,"cache count/source unchanged")
            let expected=source.key==a.key ? 0 : 1
            try require(ImportedBook.count(source.file)==(selected ? 0:expected) &&
              ImportedBook.snapshotCount(source.file)==(selected ? expected:0),"queries do not parse")
        }
        try verifyOriginals(c,root:root)
        let report:[String:Any]=["version":"F03-SELECTED-CAP-HOST-1","variant":variant,"pid":ProcessInfo.processInfo.processIdentifier,
          "books":booksCount,"rows":totalRows,"bytes":c.bytes,"results":results,"nanos":times]
        print(String(data:try JSONSerialization.data(withJSONObject:report,options:.sortedKeys),encoding:.utf8)!)
    }
}
