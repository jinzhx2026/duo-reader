import Foundation
import ZIPFoundation
#if canImport(ImageIO)
import ImageIO
#endif
#if os(Linux)
import FoundationXML
#endif

struct ImportedBook: Sendable {
    let name: String
    let paragraphs: [String]
    let language: String?
    var publicationTitle: String? = nil
    var creator: String? = nil
    var subjects: [String] = []
    var wordHeadings: [Int:Int] = [:]

    enum Failure: Error { case invalid, tooLarge, empty }
    private static func extract(_ path: String, from archive: Archive, remaining: inout Int) throws -> Data {
        guard let entry = archive[path], entry.type == .file else { throw Failure.invalid }
        guard entry.uncompressedSize <= UInt64(min(remaining, 8 << 20)) else { throw Failure.tooLarge }
        var data = Data()
        var budget = remaining
        defer { remaining = budget }
        let crc = try archive.extract(entry) { chunk in
            guard chunk.count <= budget, data.count + chunk.count <= 8 << 20 else { throw Failure.tooLarge }
            budget -= chunk.count
            data.append(chunk)
        }
        guard crc == entry.checksum else { throw Failure.invalid }
        return data
    }

    // Artwork is optional. Never use a network URL or spend the text budget on an image.
    static func coverJPEG(at url: URL) -> Data? {
        #if canImport(ImageIO)
        guard url.pathExtension.lowercased() == "epub",
              let size = try? url.resourceValues(forKeys: [.fileSizeKey]).fileSize,
              size <= 128 << 20, let archive = try? Archive(url: url, accessMode: .read) else { return nil }
        var remaining = 12 << 20
        func xml(_ path: String) -> BookXML? {
            try? BookXML(extract(path, from: archive, remaining: &remaining))
        }
        guard let path = xml("META-INF/container.xml")?.package, let opf = xml(path) else { return nil }
        let base = URL(fileURLWithPath: "/" + path).deletingLastPathComponent()
        for id in [opf.modernCover, opf.legacyCover].compactMap({ $0 }) {
            guard let href = opf.items[id], let link = URL(string: href, relativeTo: base),
                  link.isFileURL, link.host?.isEmpty != false,
                  let data = try? extract(String(link.standardizedFileURL.path.dropFirst()), from: archive, remaining: &remaining),
                  let source = CGImageSourceCreateWithData(data as CFData, nil),
                  let kind = CGImageSourceGetType(source) as String?,
                  ["public.jpeg", "public.png", "org.webmproject.webp"].contains(kind),
                  let meta = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any],
                  let width = meta[kCGImagePropertyPixelWidth] as? Int,
                  let height = meta[kCGImagePropertyPixelHeight] as? Int,
                  (1...16384).contains(width), (1...16384).contains(height),
                  width * height <= 40_000_000 else { continue }
            let options: [CFString: Any] = [kCGImageSourceCreateThumbnailFromImageAlways: true,
                kCGImageSourceCreateThumbnailWithTransform: true, kCGImageSourceThumbnailMaxPixelSize: 960]
            guard let image = CGImageSourceCreateThumbnailAtIndex(source, 0, options as CFDictionary) else { continue }
            let bytes = NSMutableData()
            guard let writer = CGImageDestinationCreateWithData(bytes, "public.jpeg" as CFString, 1, nil) else { continue }
            CGImageDestinationAddImage(writer, image, [kCGImageDestinationLossyCompressionQuality: 0.88] as CFDictionary)
            if CGImageDestinationFinalize(writer) { return bytes as Data }
        }
        #endif
        return nil
    }

    static func open(_ url: URL) throws -> ImportedBook {
        #if !os(Linux)
        let scoped = url.startAccessingSecurityScopedResource()
        defer { if scoped { url.stopAccessingSecurityScopedResource() } }
        #endif
        let size = try url.resourceValues(forKeys: [.fileSizeKey]).fileSize ?? Int.max
        return try parse(url, size: size, snapshot: nil)
    }

    // The URL only supplies the file type and name when bytes are provided.
    static func openSnapshot(_ bytes: Data, named url: URL) throws -> ImportedBook {
        try parse(url, size: bytes.count, snapshot: bytes)
    }

    private static func parse(_ url: URL, size: Int, snapshot: Data?) throws -> ImportedBook {
        let name = url.deletingPathExtension().lastPathComponent
        guard size <= 128 << 20 else { throw Failure.tooLarge }
        let ext = url.pathExtension.lowercased()
        if ext == "doc" { throw Failure.invalid }
        if ext == "docx" {
            guard size <= 8 << 20 else { throw Failure.tooLarge }
            let bytes = try snapshot ?? Data(contentsOf: url)
            return try WordPackage.read(bytes, name: name)
        }
        var blocks = [String]()
        var language: String?
        var metadata = [String:[String]]()
        if url.pathExtension.lowercased() == "epub" {
            let archive: Archive
            if let snapshot {
                archive = try Archive(data: snapshot, accessMode: .read)
            } else {
                archive = try Archive(url: url, accessMode: .read)
            }
            var remaining = 32 << 20
            func read(_ path: String) throws -> Data {
                try Self.extract(path, from: archive, remaining: &remaining)
            }
            let container = try BookXML(read("META-INF/container.xml"))
            guard let path = container.package else { throw Failure.invalid }
            let opf = try BookXML(read(path))
            language = opf.language
            metadata = opf.metadata
            let base = URL(fileURLWithPath: "/" + path).deletingLastPathComponent()
            guard opf.spine.count <= 4096 else { throw Failure.tooLarge }
            for id in opf.spine {
                guard let href = opf.items[id], let link = URL(string: href, relativeTo: base),
                      link.isFileURL, link.host == nil || link.host == "" else { throw Failure.invalid }
                let part = try BookXML(read(String(link.standardizedFileURL.path.dropFirst())))
                blocks.append(contentsOf: part.blocks)
            }
        } else {
            guard size <= 8 << 20 else { throw Failure.tooLarge }
            let data = try snapshot ?? Data(contentsOf: url)
            let utf16 = data.starts(with: [255,254]) || data.starts(with: [254,255])
            guard let text = String(data: data, encoding: utf16 ? .utf16 : .utf8),
                  !text.contains("\u{0}") else { throw Failure.invalid }
            text.enumerateLines { line, _ in blocks.append(line) }
        }
        var paragraphs = [String]()
        for block in blocks {
            let trimmed = block.trimmingCharacters(in: .whitespacesAndNewlines.union(CharacterSet(charactersIn: "\u{FEFF}")))
            guard trimmed.rangeOfCharacter(from: .alphanumerics) != nil else { continue }
            var rest = trimmed[...]
            while !rest.isEmpty {
                let prefix = rest.prefix(350)
                let end: String.Index
                if prefix.endIndex != rest.endIndex, let stop = prefix.suffix(230).lastIndex(where: {
                    $0.isWhitespace || "。！？.?!،，；।".contains($0)
                }) {
                    end = rest.index(after: stop)
                } else { end = prefix.endIndex }
                let line = rest[..<end].trimmingCharacters(in: .whitespacesAndNewlines)
                if !line.isEmpty { paragraphs.append(line) }
                guard paragraphs.count <= 100000 else { throw Failure.tooLarge }
                rest = rest[end...]
            }
        }
        guard !paragraphs.isEmpty else { throw Failure.empty }
        return ImportedBook(name: name, paragraphs: paragraphs, language: language,
                            publicationTitle: metadata["title"]?.first, creator: metadata["creator"]?.first,
                            subjects: metadata["subject"] ?? [])
    }
}

private final class BookXML: NSObject, XMLParserDelegate {
    var modernCover: String?
    var legacyCover: String?
    var package: String?
    var items = [String:String]()
    var spine = [String]()
    var language: String?
    var blocks = [String]()
    private var body = false
    private var ignore = 0
    private var buffer = ""
    var metadata = [String:[String]]()
    private var field: String?
    private var fieldText = ""
    private var locale = ""
    private var readingLocale = false
    private let breaks: Set<String> = ["p","div","br","li","h1","h2","h3","h4","h5","h6","section","blockquote","tr","body"]
    init(_ data: Data) throws {
        super.init()
        let parser = XMLParser(data: data)
        parser.shouldProcessNamespaces = true
        parser.shouldResolveExternalEntities = false
        parser.delegate = self
        guard parser.parse() else { throw ImportedBook.Failure.invalid }
    }
    private func flush() {
        if !buffer.isEmpty {
            blocks.append(buffer.split(whereSeparator: { $0.isWhitespace }).joined(separator: " "))
            buffer = ""
        }
    }
    func parser(_ parser: XMLParser, didStartElement name: String, namespaceURI: String?,
                qualifiedName: String?, attributes a: [String:String]) {
        if ignore > 0 || ["script","style","rt","rp","nav"].contains(name) { ignore += 1; return }
        switch name {
        case "rootfile": if package == nil { package = a["full-path"] }
        case "meta": if a["name"]?.lowercased() == "cover" { legacyCover = a["content"] }
        case "item":
            if let id = a["id"] {
                items[id] = a["href"]
                if a["properties"]?.split(whereSeparator: { $0.isWhitespace }).contains("cover-image") == true {
                    modernCover = id
                }
            }
        case "itemref": if a["linear"] != "no", let id = a["idref"] { spine.append(id) }
        case "title", "creator", "subject":
            if !body { field = name; fieldText = "" }
        case "language": readingLocale = true
        case "body": body = true
        default: break
        }
        if breaks.contains(name) { flush() }
    }
    func parser(_ parser: XMLParser, foundCharacters string: String) {
        guard ignore == 0 else { return }
        if field != nil { fieldText.append(string) }
        if body { buffer.append(string) }
        if readingLocale { locale.append(string) }
    }
    func parser(_ parser: XMLParser, didEndElement name: String, namespaceURI: String?, qualifiedName: String?) {
        if ignore > 0 { ignore -= 1; return }
        if breaks.contains(name) { flush() }
        if field == name {
            let value = fieldText.trimmingCharacters(in: .whitespacesAndNewlines)
            if !value.isEmpty, (metadata[name]?.count ?? 0) < 12 {
                metadata[name, default: []].append(String(value.prefix(160)))
            }
            field = nil
        }
        if name == "body" { body = false }
        if name == "language" {
            if language == nil { language = locale.trimmingCharacters(in: .whitespacesAndNewlines) }
            readingLocale = false
        }
    }
}


// DOCX subset: bounded, non-spanned classic ZIP. No extraction to disk, URL resolution or preview.
#if os(Linux)
import CZlib
#else
import zlib
#endif

private enum WordPackage {
    typealias Failure = ImportedBook.Failure

    // Validate both headers before allocating. Decode into an exact, bounded output buffer.
    static func read(_ data: Data, name: String) throws -> ImportedBook {
        guard data.count <= 8 << 20 else { throw Failure.tooLarge }
        let b = [UInt8](data)
        func u16(_ i: Int) -> Int { Int(b[i]) | Int(b[i+1]) << 8 }
        func u32(_ i: Int) -> Int { u16(i) | u16(i+2) << 16 }
        let end = b.count - 22
        guard end >= 0, u32(end) == 0x06054b50, u32(end+4) == 0, u16(end+20) == 0,
              u16(end+8) == u16(end+10), (1...256).contains(u16(end+10)) else { throw Failure.invalid }
        let directory = u32(end+16)
        guard directory + u32(end+12) == end else { throw Failure.invalid }
        var cursor = directory, remaining = 24 << 20
        var parts = [String:Data](), names = Set<String>(), spans = [Range<Int>]()
        for _ in 0..<u16(end+10) {
            guard cursor + 46 <= end, u32(cursor) == 0x02014b50 else { throw Failure.invalid }
            let flags = u16(cursor+8), method = u16(cursor+10), crc = u32(cursor+16)
            let packed = u32(cursor+20), size = u32(cursor+24), n = u16(cursor+28)
            let local = u32(cursor+42), start = cursor+46
            guard flags & ~0x806 == 0, method == 0 || method == 8,
                  u16(cursor+34) == 0, u16(cursor+40) & 0xf000 != 0xa000,
                  (1...240).contains(n), start+n <= end,
                  let path = String(bytes: b[start..<start+n], encoding: .utf8),
                  path.unicodeScalars.allSatisfy({ $0.value >= 32 }),
                  !path.contains("\\"), !path.contains(":"), !path.contains("%"),
                  !path.split(separator: "/", omittingEmptySubsequences: false).contains(where: { $0 == ".." || $0 == "." || $0.isEmpty }),
                  names.insert(path.lowercased()).inserted,
                  !path.lowercased().hasSuffix(".bin"), !path.hasPrefix("word/embeddings/"),
                  local+30+n <= directory, u32(local) == 0x04034b50, u16(local+6) == flags,
                  u16(local+8) == method, u32(local+14) == crc, u32(local+18) == packed,
                  u32(local+22) == size, u16(local+26) == n,
                  b[local+30..<local+30+n].elementsEqual(b[start..<start+n]) else { throw Failure.invalid }
            cursor = start+n+u16(cursor+30)+u16(cursor+32)
            let offset = local+30+n+u16(local+28)
            guard cursor <= end, offset + packed <= directory else { throw Failure.invalid }
            let span = local..<offset+packed
            guard !spans.contains(where: { $0.overlaps(span) }) else { throw Failure.invalid }
            spans.append(span)
            guard size <= min(remaining, 8 << 20), size <= max(65536, packed*200) else { throw Failure.tooLarge }
            remaining -= size
            let bytes = try inflatePart(Array(b[offset..<offset+packed]), method, size)
            let checksum = bytes.withUnsafeBufferPointer { crc32(0, $0.baseAddress, UInt32(size)) }
            guard Int(checksum) == crc else { throw Failure.invalid }
            if ["[Content_Types].xml","_rels/.rels","word/document.xml","word/footnotes.xml"].contains(path) {
                guard size <= 4 << 20 else { throw Failure.tooLarge }
                parts[path] = Data(bytes)
            }
        }
        guard cursor == end, spans.reduce(0, { $0 + $1.count }) == directory,
              let types = parts["[Content_Types].xml"], let links = parts["_rels/.rels"],
              let body = parts["word/document.xml"] else { throw Failure.invalid }
        let reader = WordFlow()
        try reader.consume(types, root: "Types")
        try reader.consume(links, root: "Relationships")
        guard reader.docType, reader.docLink else { throw Failure.invalid }
        try reader.consume(body, root: "document")
        guard reader.hasBody, reader.hasText else { throw Failure.empty }
        if !reader.references.isEmpty {
            guard let notes = parts["word/footnotes.xml"] else { throw Failure.invalid }
            try reader.consume(notes, root: "footnotes")
            guard reader.references == reader.notes else { throw Failure.invalid }
        }
        var book = ImportedBook(name: name, paragraphs: reader.rows, language: nil)
        book.wordHeadings = reader.headings
        return book
    }

    private static func inflatePart(_ input: [UInt8], _ method: Int, _ size: Int) throws -> [UInt8] {
        if method == 0 {
            guard input.count == size else { throw Failure.invalid }
            return input
        }
        var stream = z_stream()
        guard inflateInit2_(&stream, -15, zlibVersion(), Int32(MemoryLayout<z_stream>.size)) == Z_OK else {
            throw Failure.invalid
        }
        defer { inflateEnd(&stream) }
        var output = [UInt8](repeating: 0, count: size+1)
        let result = input.withUnsafeBufferPointer { src in
            output.withUnsafeMutableBufferPointer { dst -> Int32 in
                stream.next_in = UnsafeMutablePointer(mutating: src.baseAddress)
                stream.avail_in = UInt32(src.count)
                stream.next_out = dst.baseAddress
                stream.avail_out = UInt32(dst.count)
                return inflate(&stream, Z_FINISH)
            }
        }
        guard result == Z_STREAM_END, stream.total_out == size, stream.total_in == input.count else {
            throw Failure.invalid
        }
        output.removeLast()
        return output
    }
}

private final class WordFlow: NSObject, XMLParserDelegate {
    private let word = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    private let office = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"
    private let package = "http://schemas.openxmlformats.org/package/2006/"
    private var root = "", stack = [String](), count = 0, budget = 2 << 20
    private var bad = false, text = "", level: Int?, note: Int?
    private var table = 0, row = 0, column = 0, cell = [String]()
    var hasBody = false, hasText = false, docType = false, docLink = false
    var references = Set<Int>(), notes = Set<Int>()
    private var defined = Set<Int>()
    var rows = [String](), headings = [Int:Int]()

    func consume(_ data: Data, root: String) throws {
        guard !data.contains(0), let xml = String(data: data, encoding: .utf8),
              !xml.contains("<!DOCTYPE"), !xml.contains("<!ENTITY"),
              !xml.contains("<![CDATA[") else { throw ImportedBook.Failure.invalid }
        // Strip the declaration only after validating its UTF-8 encoding. Never allow
        // a second charset to reinterpret bytes after the DTD check above.
        var content = xml[...]
        if content.first == "\u{FEFF}" { content = content.dropFirst() }
        if content.hasPrefix("<?xml") {
            guard let header = content.prefix(256).range(of: "?>") else { throw ImportedBook.Failure.invalid }
            let declaration = String(content[..<header.upperBound])
            guard declaration.range(of: #"^<\?xml\s+version\s*=\s*(['"])1\.0\1(?:\s+encoding\s*=\s*(['"])UTF-8\2)?(?:\s+standalone\s*=\s*(['"])(?:yes|no)\3)?\s*\?>$"#,
                                    options: [.regularExpression, .caseInsensitive]) != nil else { throw ImportedBook.Failure.invalid }
            content = content[header.upperBound...]
        }
        guard !content.lowercased().contains("<?xml") else { throw ImportedBook.Failure.invalid }
        self.root = root
        let p = XMLParser(data: Data(content.utf8))
        p.shouldProcessNamespaces = true
        p.shouldResolveExternalEntities = false
        p.externalEntityResolvingPolicy = .never
        p.delegate = self
        guard p.parse(), p.parserError == nil, !bad, stack.isEmpty else { throw ImportedBook.Failure.invalid }
    }

    private func stop(_ p: XMLParser) { bad = true; p.abortParsing() }
    private func emit(_ line: String, _ p: XMLParser, heading: Int? = nil) {
        guard !line.isEmpty else { return }
        budget -= line.utf8.count
        guard budget >= 0, rows.count < 20000, line.utf8.count <= 16384 else { stop(p); return }
        if let heading { headings[rows.count] = heading }
        rows.append(line)
    }
    func parser(_ p: XMLParser, didStartElement name: String, namespaceURI ns: String?,
                qualifiedName: String?, attributes a: [String:String]) {
        count += 1
        guard count <= 150000, stack.count < 64, a.count <= 64 else { stop(p); return }
        let parent = stack.last
        if parent == nil {
            let uri = root == "Types" ? package+"content-types" : (root == "Relationships" ? package+"relationships" : word)
            guard name == root, ns == uri else { stop(p); return }
        }
        if root == "Types" || root == "Relationships" {
            stack.append(name)
            if parent == "Types", name == "Override", ns == package+"content-types", a["PartName"] == "/word/document.xml" {
                guard !docType, a["ContentType"] == "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml" else { stop(p); return }
                docType = true
            }
            if parent == "Relationships", name == "Relationship", ns == package+"relationships", a["Type"] == office {
                guard !docLink, a["TargetMode"] != "External", ["word/document.xml","/word/document.xml"].contains(a["Target"] ?? "") else { stop(p); return }
                docLink = true
            }
            return
        }
        guard ns == word else { stack.append("_"); return }
        let value = a["w:val"] ?? a["val"] ?? ""
        switch name {
        case "body":
            guard parent == "document", !hasBody else { stop(p); return }
            hasBody = true
        case "p":
            guard !stack.contains("p"), stack.contains("body") || stack.contains("footnote") else { stop(p); return }
            text = ""; level = nil
        case "pStyle" where parent == "pPr":
            let key = value.lowercased().replacingOccurrences(of: " ", with: "")
            if key == "title" || key == "标题" { level = 1 }
            for n in 1...9 where key == "heading\(n)" || key == "标题\(n)" { level = n }
        case "outlineLvl" where parent == "pPr":
            if let n = Int(value), (0...8).contains(n) { level = n+1 }
        case "tbl":
            guard parent == "body" else { stop(p); return }
            table += 1; row = 0
        case "tr":
            guard parent == "tbl" else { stop(p); return }
            row += 1; column = 0
        case "tc":
            guard parent == "tr", column < 64 else { stop(p); return }
            column += 1; cell = []
        case "gridSpan","vMerge","hMerge","gridBefore","gridAfter","altChunk","object","txbxContent","del","moveFrom","moveTo":
            stop(p); return
        case "footnote":
            guard parent == "footnotes", let n = Int(a["w:id"] ?? a["id"] ?? ""), defined.insert(n).inserted else { stop(p); return }
            note = n
        case "footnoteReference":
            guard stack.contains("p"), root == "document", let n = Int(a["w:id"] ?? a["id"] ?? ""), n >= 0 else { stop(p); return }
            references.insert(n); text += "〔脚注\(n)〕"
        case "tab": text += "\t"
        case "br","cr": text += "\n"
        case "drawing","pict": text += "〔图形仅保留于原件〕"
        default: break
        }
        stack.append(name)
    }
    func parser(_ p: XMLParser, foundCharacters string: String) {
        guard stack.last == "t", stack.contains("p") else { return }
        text += string
        if root == "document" && !string.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty { hasText = true }
    }
    func parser(_ p: XMLParser, didEndElement name: String, namespaceURI ns: String?, qualifiedName: String?) {
        guard let tag = stack.popLast() else { stop(p); return }
        guard ns == word else { return }
        switch tag {
        case "p":
            let line = text.trimmingCharacters(in: .whitespacesAndNewlines)
            guard !line.isEmpty else { return }
            if let n = note {
                if references.contains(n) {
                    notes.insert(n); emit("〔脚注\(n)〕"+line, p)
                }
            } else if stack.contains("tc") {
                cell.append(line)
            } else { emit(line, p, heading: level) }
        case "tc":
            let value = cell.isEmpty ? "（空）" : cell.joined(separator: "\n")
            emit("表\(table) 第\(row)行 第\(column)列："+value, p)
        case "footnote": note = nil
        default: break
        }
    }
}
