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
