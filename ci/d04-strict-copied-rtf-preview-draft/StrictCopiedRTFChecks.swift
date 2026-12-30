// Dormant real synthetic descriptor->stage->RTF preview. No App ownership, catalog or UI.
import Foundation
import Glibc

@main struct StrictCopiedRTFChecks {
    enum Failure: Error { case refused }
    struct Stage {
        let name: String
        let bytes: Data
        let ticket: PendingFixtureStore.Ticket
        let request: UUID
        let digest: String
    }
    // Preview selection and reading coordinates are representation-scoped;
    // no original-layout, rendered viewport, persisted record or mapping claim.
    enum Preview: Equatable {
        case held
        case literal(String)
        case adaptive([String])
    }
    enum Location {
        case literalByte(Int)
        case adaptiveRow(Int, character: Int)
    }
    struct Anchor {
        let digest: String
        let format: String
        let version: Int
        let location: Location
    }
    static func admitsShape(_ bytes: Data) -> Bool {
        // Deliberately not an RTF authenticity or grammar assertion.
        bytes.starts(with: Data("{\\rtf1\\".utf8)) ||
        bytes.starts(with: Data("{\\rtf1 ".utf8))
    }
    static func choose(_ bytes: Data, adaptive: Bool) -> Preview {
        guard admitsShape(bytes),
              let result = try? LocalRTFPreview.initial(bytes, requestedAdaptive: adaptive)
        else { return .held }
        switch result {
        case .literal(let source): return .literal(source)
        case .adaptive(let rows): return .adaptive(rows)
        }
    }
    static func compatible(_ anchor: Anchor, digest: String, preview: Preview) -> Bool {
        guard anchor.digest == digest, anchor.format == "rtf", anchor.version == 1 else { return false }
        switch (anchor.location, preview) {
        case (.literalByte(let index), .literal(let text)):
            return index >= 0 && index < text.utf8.count
        case (.adaptiveRow(let row, let character), .adaptive(let rows)):
            return rows.indices.contains(row) && character >= 0 && character < rows[row].count
        default: return false
        }
    }

    @MainActor static func main() throws {
        guard CommandLine.arguments.count == 2 else { throw Failure.refused }
        let inputs = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
        let hashes = try JSONDecoder().decode([String:String].self,
            from: Data(contentsOf: inputs.appendingPathComponent("hashes.json")))
        let sampleNames = ["plain.rtf","second.rtf","unsupported.rtf","renamed.rtf",
                           "encoding.rtf","badversion.rtf","oversize.rtf","other.rtfd","other.data"]
        guard Set(hashes.keys) == Set(sampleNames), Set(hashes.values).count == sampleNames.count,
              hashes.values.allSatisfy({ $0.count == 64 && $0.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) } })
        else { throw Failure.refused }
        var template = Array((FileManager.default.temporaryDirectory.path + "/strictrtf.XXXXXX").utf8CString)
        guard let dir = template.withUnsafeMutableBufferPointer({ b -> String? in
            guard let base = b.baseAddress, let path = mkdtemp(base) else { return nil }
            return String(cString: path)
        }) else { throw Failure.refused }
        let root = URL(fileURLWithPath: dir, isDirectory: true)
        defer { try? FileManager.default.removeItem(at: root) } // synthetic root only
        let source = root.appendingPathComponent("copy", isDirectory: true)
        let pendingRoot = root.appendingPathComponent("pending-root", isDirectory: true)
        for d in [source,pendingRoot] {
            guard d.path.withCString({ mkdir($0,0o700) }) == 0 else { throw Failure.refused }
        }
        var originals = [String:Data]()
        for name in sampleNames {
            let bytes = try Data(contentsOf: inputs.appendingPathComponent(name))
            originals[name] = bytes
            let path = source.appendingPathComponent(name)
            try bytes.write(to: path)
            guard path.path.withCString({ chmod($0,0o600) }) == 0 else { throw Failure.refused }
        }
        let fd = pendingRoot.path.withCString { open($0,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC) }
        guard fd >= 0 else { throw Failure.refused }
        defer { _ = close(fd) }
        let store = try PendingFixtureStore(ownedSyntheticParent: fd)
        let pending = pendingRoot.appendingPathComponent("AdmissionPending", isDirectory: true)
        var count = 0
        var stages = [Stage]()
        func checked(_ ok: Bool) throws { guard ok else { throw Failure.refused }; count += 1 }
        func contents() throws -> Set<String> { Set(try FileManager.default.contentsOfDirectory(atPath: pending.path)) }
        func capture(_ name: String) throws -> Stage {
            guard let expected = originals[name], let digest = hashes[name] else { throw Failure.refused }
            let bytes = try StrictCopiedSourceRead.capture(source.appendingPathComponent(name), format: .rtf, trustedRoot: source)
            guard bytes == expected else { throw Failure.refused }
            let request = UUID()
            let ticket = try store.stage(request: request, format: .rtf, bytes: bytes)
            guard store.retainedObservation(ticket) else { throw Failure.refused }
            let stage = Stage(name:name, bytes:bytes, ticket:ticket, request:request, digest:digest)
            stages.append(stage); return stage
        }
        // Fixture request is not catalog/reader authority. Current reader
        // generation must be independently issued, consumed and validated in App.
        func preview(_ s: Stage, active: String, expected: UUID, requested: UUID, adaptive: Bool, cancelled: Bool = false) -> Preview? {
            guard !cancelled, s.digest == active, expected == requested,
                  store.retainedObservation(s.ticket) else { return nil }
            let result = choose(s.bytes, adaptive: adaptive)
            guard store.retainedObservation(s.ticket) else { return nil }
            return result
        }
        let token = UUID()
        func current(_ s: Stage, _ adaptive: Bool=false) -> Preview? {
            preview(s,active:s.digest,expected:token,requested:token,adaptive:adaptive)
        }
        func exact(_ result: Preview?, _ bytes: Data) -> Bool {
            guard case .literal(let value)? = result else { return false }
            return value.utf8.elementsEqual(bytes)
        }
        let caps = ["epub":128<<20,"docx":8<<20,"md":1<<20,"html":1<<20,"htm":1<<20,
                    "csv":1<<20,"tsv":1<<20,"json":1<<20,"rtf":1<<20]
        try checked(caps.allSatisfy { name, cap in
            StrictCopiedSourceRead.Format(rawValue:name)?.cap == cap &&
            PendingFixtureStore.Format(rawValue:name)?.cap == cap
        })
        try checked(["rtfd","doc","txt","pdf","data"].allSatisfy {
            StrictCopiedSourceRead.Format(rawValue:$0)==nil && PendingFixtureStore.Format(rawValue:$0)==nil
        })
        let a = try capture("plain.rtf")
        let b = try capture("second.rtf")
        try checked(exact(current(a),a.bytes))
        try checked(exact(current(b),b.bytes))
        guard case .adaptive(let ar)? = current(a,true), case .adaptive(let br)? = current(b,true) else { throw Failure.refused }
        try checked(ar == ["标题 {A} \\", "line\tB", "Visible A B"])
        try checked(br == ["Second book","Different row"])
        try checked(exact(current(a,false),a.bytes) && exact(current(b),b.bytes))
        let field = try capture("unsupported.rtf")
        try checked(exact(current(field,true),field.bytes))
        let renamed = try capture("renamed.rtf")
        try checked(current(renamed,false) == .held && current(renamed,true) == .held)
        let encoding = try capture("encoding.rtf")
        try checked(current(encoding,false) == .held && current(encoding,true) == .held)
        let badversion = try capture("badversion.rtf")
        try checked(current(badversion,false) == .held && current(badversion,true) == .held)
        try checked(preview(a,active:b.digest,expected:token,requested:token,adaptive:true)==nil)
        try checked(preview(a,active:a.digest,expected:token,requested:UUID(),adaptive:true)==nil)
        try checked(preview(a,active:a.digest,expected:token,requested:token,adaptive:true,cancelled:true)==nil)
        let lit = Anchor(digest:a.digest,format:"rtf",version:1,location:.literalByte(0))
        let adapt = Anchor(digest:a.digest,format:"rtf",version:1,location:.adaptiveRow(0,character:0))
        try checked(compatible(lit,digest:a.digest,preview:.literal(String(decoding:a.bytes,as:UTF8.self))))
        try checked(compatible(adapt,digest:a.digest,preview:.adaptive(ar)))
        try checked(!compatible(lit,digest:a.digest,preview:.adaptive(ar)) && !compatible(adapt,digest:a.digest,preview:.literal(String(decoding:a.bytes,as:UTF8.self))))
        try checked(!compatible(adapt,digest:b.digest,preview:.adaptive(br)))
        try checked(!compatible(adapt,digest:a.digest,preview:.held))
        try checked(!compatible(Anchor(digest:a.digest,format:"rtf",version:2,location:.adaptiveRow(0,character:0)),digest:a.digest,preview:.adaptive(ar)))
        try checked(!compatible(Anchor(digest:a.digest,format:"rtf",version:1,location:.adaptiveRow(-1,character:0)),digest:a.digest,preview:.adaptive(ar)) &&
                    !compatible(Anchor(digest:a.digest,format:"rtf",version:1,location:.literalByte(a.bytes.count)),digest:a.digest,preview:.literal(String(decoding:a.bytes,as:UTF8.self))))
        let before = try contents()
        for name in ["oversize.rtf","other.rtfd","other.data"] {
            do { _ = try capture(name); throw Failure.refused }
            catch StrictCopiedSourceRead.Failure.refused { try checked(try contents() == before) }
        }
        do { _ = try store.stage(request:a.request,format:.rtf,bytes:b.bytes); throw Failure.refused }
        catch PendingFixtureStore.Failure.refused { try checked(try contents()==before && store.retainedObservation(a.ticket)) }
        // Source and captured stage actual raw bytes before deliberate synthetic fault.
        for (name, expected) in originals {
            guard try Data(contentsOf:source.appendingPathComponent(name)) == expected else { throw Failure.refused }
        }
        for s in stages {
            let leaf = pending.appendingPathComponent(s.request.uuidString.lowercased()+".rtf")
            guard try Data(contentsOf:leaf) == s.bytes, store.retainedObservation(s.ticket) else { throw Failure.refused }
        }
        try checked(stages.count==6 && before.count==6)
        // Mutate only one disposable held synthetic stage; never the donor original.
        // Neither repair nor re-adopt it. Confirm B's distinct stage unaffected.
        let damaged = pending.appendingPathComponent(a.request.uuidString.lowercased()+".rtf")
        var changed = a.bytes; changed[changed.startIndex] ^= 1
        try changed.write(to:damaged)
        try checked(current(a,true)==nil && !store.retainedObservation(a.ticket))
        try checked(exact(current(b),b.bytes) && store.retainedObservation(b.ticket))
        try checked(try Data(contentsOf:source.appendingPathComponent(a.name))==a.bytes &&
                    Data(contentsOf:damaged)==changed && contents()==before)
        guard count==29 else { throw Failure.refused }
        print("D04 STRICT COPIED RTF PREVIEW SYNTHETIC OK 29")
    }
}
