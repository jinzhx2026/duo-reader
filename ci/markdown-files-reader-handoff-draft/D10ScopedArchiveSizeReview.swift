// App-free scope review. The default four-format eligibility function is
// extracted verbatim from dormant archive-transaction.patch (immutable source).
import Foundation
enum ArchiveScopeReview {
    enum Failure: Error { case invalidIdentity }
    private static func canonicalSize(id: String, file: String) throws -> Int64 {
        guard id.utf8.count == 64, id.utf8.allSatisfy({
            (48...57).contains($0) || (97...102).contains($0)
        }) else { throw Failure.invalidIdentity }
        switch file {
        case id + ".txt", id + ".docx": return 8 << 20
        case id + ".epub", id + ".pdf": return 128 << 20
        default: throw Failure.invalidIdentity
        }
    }

    // New explicit Markdown admission use only; do not insert this into the
    // shared restore/default paths. Call-site ownership is independently required.
    static func cap(id: String, file: String, markdownStage: Bool = false) throws -> Int64 {
        if markdownStage {
            guard id.utf8.count == 64, id.utf8.allSatisfy({
                (48...57).contains($0) || (97...102).contains($0)
            }), file.utf8.elementsEqual((id + ".md").utf8) else { throw Failure.invalidIdentity }
            return 1 << 20
        }
        return try canonicalSize(id: id, file: file)
    }
}
let id = String(repeating: "a", count: 64)
var passed = 0
func expect(_ i: String, _ f: String, _ enabled: Bool, _ value: Int64?) {
    do {
        let result = try ArchiveScopeReview.cap(id: i, file: f, markdownStage: enabled)
        guard result == value else { fatalError("unexpected admitted cap") }
    } catch {
        guard value == nil else { fatalError("unexpected rejection") }
    }
    passed += 1
}
expect(id,id+".md",false,nil)
expect(id,id+".md",true,1<<20)
expect(id,id+".MD",true,nil)
expect(id,id+".txt",true,nil)
expect(id,id+".md/other",true,nil)
expect(id+"b",id+"b.md",true,nil)
let upper = id.uppercased()
expect(upper,upper+".md",true,nil)
expect(id,id+".txt",false,8<<20)
expect(id,id+".docx",false,8<<20)
expect(id,id+".epub",false,128<<20)
expect(id,id+".pdf",false,128<<20)
expect(id,id+".unknown",false,nil)
print("D10_SCOPE_CONTROLS=\(passed)")
