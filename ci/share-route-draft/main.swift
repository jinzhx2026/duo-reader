import Foundation
import UniformTypeIdentifiers

func require(_ condition: @autoclosure () -> Bool, _ message: String) {
    if !condition() { fatalError(message) }
}
let expected: [BookInbox.Format: String] = [
    .epub: "org.idpf.epub-container", .txt: "public.plain-text",
    .pdf: "com.adobe.pdf", .docx: "org.openxmlformats.wordprocessingml.document"
]
require(Set(BookInbox.types) == Set(expected.values) && BookInbox.types.count == 4, "exact types")
for (format, identifier) in expected {
    require(format.typeIdentifier == identifier, "canonical type")
    require(UTType(identifier) != nil, "registered type")
    require(UTType(filenameExtension: format.rawValue)?.identifier == identifier, "extension type")
    require(BookInbox.shareType(["public.file-url", identifier])?.format == format, "typed provider")
    require(BookInbox.shareType([identifier])?.identifier == identifier, "exact file representation")
    require(BookInbox.resolveFormat(suffix: format.rawValue.uppercased(), declared: nil) == format, "upper extension")
    require(BookInbox.resolveFormat(suffix: "", declared: format) == format, "typed missing extension")
    require(BookInbox.resolveFormat(suffix: "other", declared: format) == nil, "unknown extension refused")
    for other in BookInbox.Format.allCases where other != format {
        require(BookInbox.shareType([identifier, other.typeIdentifier]) == nil, "ambiguous provider refused")
        require(BookInbox.resolveFormat(suffix: other.rawValue, declared: format) == nil, "type mismatch refused")
    }
}
for id in ["public.utf8-plain-text", "public.utf16-plain-text", "public.utf16-external-plain-text"] {
    require(BookInbox.shareType([id])?.format == .txt, "text encoding")
    require(BookInbox.shareType([id, "public.plain-text"])?.identifier == "public.plain-text", "canonical selection")
}
for id in ["public.data", "public.file-url", "public.zip-archive", "public.text", "public.image"] {
    require(BookInbox.shareType([id]) == nil, "untyped provider")
}
require(BookInbox.resolveFormat(suffix: "", declared: nil) == nil, "untyped missing extension")
require(BookInbox.Format.txt.maxBytes == 8 << 20 && BookInbox.Format.docx.maxBytes == 8 << 20 &&
        BookInbox.Format.pdf.maxBytes == 128 << 20 && BookInbox.Format.epub.maxBytes == 128 << 20, "limits")

let root = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let fm = FileManager.default
try fm.createDirectory(at: root, withIntermediateDirectories: false)
let inbox = root.appendingPathComponent("inbox", isDirectory: true)
for format in BookInbox.Format.allCases {
    // Staging is byte transfer only; a parser acceptance claim needs real fixtures.
    let payload = Data(("synthetic-staging-" + format.rawValue).utf8)
    let bare = root.appendingPathComponent(format.rawValue + "-input")
    try payload.write(to: bare)
    let copied = try BookInbox.stage(bare, into: inbox, declared: format)
    require(copied.pathExtension == format.rawValue, "fallback extension")
    let copiedBytes = try Data(contentsOf: copied)
    require(copiedBytes == payload, "exact staged bytes")
    let explicit = root.appendingPathComponent("book-" + format.rawValue).appendingPathExtension(format.rawValue.uppercased())
    try payload.write(to: explicit)
    let local = try BookInbox.stage(explicit, into: inbox)
    require(local.pathExtension == format.rawValue, "direct file extension")
    let localBytes = try Data(contentsOf: local)
    require(localBytes == payload, "local exact bytes")
    let before = Set(try fm.contentsOfDirectory(atPath: inbox.path))
    let wrong = BookInbox.Format.allCases.first { $0 != format }!
    do {
        _ = try BookInbox.stage(explicit, into: inbox, declared: wrong)
        fatalError("mismatched provider was accepted")
    } catch {}
    let after = Set(try fm.contentsOfDirectory(atPath: inbox.path))
    require(before == after, "mismatch published a file")
    let oversize = root.appendingPathComponent("too-large-" + format.rawValue).appendingPathExtension(format.rawValue)
    require(fm.createFile(atPath: oversize.path, contents: Data()), "test file")
    let handle = try FileHandle(forWritingTo: oversize)
    try handle.truncate(atOffset: UInt64(format.maxBytes) + 1)
    try handle.close()
    do {
        _ = try BookInbox.stage(oversize, into: inbox, declared: format)
        fatalError("oversize accepted")
    } catch {}
    let final = Set(try fm.contentsOfDirectory(atPath: inbox.path))
    require(before == final, "oversize published a file")
}
print("SHARE_ROUTE_HOST_MATRIX_OK")
