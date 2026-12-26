import Foundation
#if os(Linux)
import FoundationXML
#endif

/// Optional, conservative chapter provenance. These are existing normalized
/// paragraph indices, not new text, offsets, reading history or a digest.
struct EPUBChapterProvenance: Equatable, Sendable {
    struct SpinePart {
        let id: String
        let path: String
        let paragraphs: Range<Int>
        let explicitlyChapter: Bool
    }

    struct Chapter: Equatable, Sendable {
        let path: String
        let spineID: String
        let label: String
        let paragraphs: Range<Int>
    }

    struct Link {
        let href: String
        let label: String
    }

    let chapters: [Chapter]

    /// Conservative root-relative lexical resolution for optional metadata.
    /// Unsupported encoded paths/fragments and external links fail closed.
    static func resolve(_ href: String, relativeTo file: String) -> String? {
        func plain(_ value: String) -> Bool {
            !value.isEmpty && !value.hasPrefix("/") && !value.contains("%") &&
            !value.contains("#") && !value.contains("?") && !value.contains(":") &&
            !value.contains("\\") &&
            value.unicodeScalars.allSatisfy { $0.value > 32 && $0.value != 127 }
        }
        guard plain(href), plain(file) else { return nil }
        let base = file.split(separator: "/", omittingEmptySubsequences: false)
        guard base.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".." }) else { return nil }
        var path = base.dropLast().map(String.init)
        for part in href.split(separator: "/", omittingEmptySubsequences: false) {
            switch part {
            case "": return nil
            case ".": continue
            case "..":
                guard !path.isEmpty else { return nil }
                path.removeLast()
            default: path.append(String(part))
            }
        }
        return path.isEmpty ? nil : path.joined(separator: "/")
    }

    /// A spine item alone is never a chapter. Require a flat actual TOC
    /// link uniquely referencing an explicitly whole-body chapter and exact
    /// emitted paragraph span, with no gaps or ambiguous duplicate targets.
    static func map(navPath: String, links: [Link], parts: [SpinePart],
                    paragraphCount: Int) -> EPUBChapterProvenance? {
        guard !links.isEmpty, !parts.isEmpty, paragraphCount > 0,
              links.count <= 256, parts.count <= 4096 else { return nil }
        var cursor = 0
        var seenParts = Set<Data>()
        // ZIPFoundation lookup uses canonical String equality. Reject aliases
        // even if their UTF-8 byte keys are distinct.
        var canonicalParts = Set<String>()
        for part in parts {
            guard !part.id.isEmpty, !part.path.isEmpty, seenParts.insert(Data(part.path.utf8)).inserted,
                  canonicalParts.insert(part.path).inserted,
                  part.paragraphs.lowerBound == cursor,
                  part.paragraphs.upperBound <= paragraphCount else { return nil }
            cursor = part.paragraphs.upperBound
        }
        guard cursor == paragraphCount else { return nil }

        var chapters = [Chapter]()
        var used = Set<Data>()
        var lastEnd = 0
        for link in links {
            guard let path = resolve(link.href, relativeTo: navPath),
                  used.insert(Data(path.utf8)).inserted,
                  !link.label.isEmpty, link.label.count <= 160,
                  let part = parts.first(where: { $0.path.utf8.elementsEqual(path.utf8) }),
                  part.explicitlyChapter, !part.paragraphs.isEmpty,
                  part.paragraphs.lowerBound >= lastEnd else { return nil }
            chapters.append(Chapter(path: part.path, spineID: part.id,
                                    label: link.label, paragraphs: part.paragraphs))
            lastEnd = part.paragraphs.upperBound
        }
        // No silent omission of another explicitly marked chapter.
        guard parts.filter(\.explicitlyChapter).count == chapters.count else { return nil }
        return EPUBChapterProvenance(chapters: chapters)
    }

    /// Independent metadata-only scan. Existing parser not affected if any
    /// XML, namespace, hierarchy or supported-subset check fails.
    static func links(in data: Data) -> [Link]? {
        guard data.count <= 1 << 20, let scan = Scan(data, mode: .navigation),
              scan.tocCount == 1, scan.bodyCount == 1, !scan.links.isEmpty else { return nil }
        return scan.links
    }

    static func wholeBodyIsChapter(_ data: Data) -> Bool? {
        guard data.count <= 1 << 20, let scan = Scan(data, mode: .chapter), scan.bodyCount == 1 else { return nil }
        if scan.chapterMarkers == 0 { return false }
        guard scan.chapterBody && scan.chapterMarkers == 1 else { return nil }
        return true
    }

    private final class Scan: NSObject, XMLParserDelegate {
        enum Mode: Equatable { case navigation, chapter }
        let mode: Mode
        private let namespace = "http://www.idpf.org/2007/ops"
        private let html = "http://www.w3.org/1999/xhtml"
        private var stack = [String]()
        private var bad = false
        private var tocDepth: Int?
        private var linkDepth: Int?
        private var href: String?
        private var label = ""
        private var itemLink = false
        private var listCount = 0
        var tocCount = 0
        var bodyCount = 0
        var chapterBody = false
        var chapterMarkers = 0
        var links = [Link]()

        init?(_ data: Data, mode: Mode) {
            self.mode = mode
            super.init()
            let parser = XMLParser(data: data)
            parser.shouldProcessNamespaces = false
            parser.shouldResolveExternalEntities = false
            parser.delegate = self
            guard parser.parse(), !bad, stack.isEmpty else { return nil }
        }

        func parser(_ parser: XMLParser, didStartElement name: String, namespaceURI: String?,
                    qualifiedName: String?, attributes a: [String:String]) {
            let parent = stack.last
            stack.append(name)
            guard stack.count <= 64 else { bad = true; parser.abortParsing(); return }
            if stack.count == 1 {
                guard name == "html", a["xmlns"] == html, a["xmlns:epub"] == namespace else {
                    bad = true; parser.abortParsing(); return
                }
            } else if a.keys.contains(where: { $0 == "xmlns" || $0.hasPrefix("xmlns:") }) {
                bad = true; parser.abortParsing(); return
            }
            // xml:base changes link semantics; intentionally not supported.
            if a["xml:base"] != nil { bad = true; parser.abortParsing(); return }
            let types = a["epub:type"]?.split(whereSeparator: { $0.isWhitespace }).map(String.init) ?? []
            if name == "body" {
                bodyCount += 1
                chapterBody = parent == "html" && types == ["chapter"]
            }
            if types.contains("chapter") { chapterMarkers += 1 }
            guard mode == .navigation else { return }
            if name == "nav", types.contains("toc") {
                guard tocDepth == nil, stack.contains("body") else { bad = true; parser.abortParsing(); return }
                tocCount += 1; tocDepth = stack.count
            } else if let depth = tocDepth {
                let relative = stack.count - depth
                if name == "ol" {
                    guard relative == 1, listCount == 0 else { bad = true; parser.abortParsing(); return }
                    listCount += 1
                } else if name == "li" {
                    guard relative == 2, parent == "ol" else { bad = true; parser.abortParsing(); return }
                    itemLink = false
                } else if name == "a" {
                    guard relative == 3, parent == "li", !itemLink, let path = a["href"] else {
                        bad = true; parser.abortParsing(); return
                    }
                    itemLink = true; linkDepth = stack.count; href = path; label = ""
                } else if relative >= 2 && linkDepth == nil {
                    bad = true; parser.abortParsing()
                } else if linkDepth != nil && !["span","em","strong","b","i"].contains(name) {
                    bad = true; parser.abortParsing()
                }
            }
        }

        func parser(_ parser: XMLParser, foundCharacters string: String) {
            if linkDepth != nil {
                label += string
                if label.utf8.count > 4096 { bad = true; parser.abortParsing() }
            }
        }

        func parser(_ parser: XMLParser, didEndElement name: String, namespaceURI: String?, qualifiedName: String?) {
            if stack.last != name { bad = true; parser.abortParsing(); return }
            if let linkDepth, linkDepth == stack.count {
                let text = label.split(whereSeparator: { $0.isWhitespace }).joined(separator: " ")
                guard let href, !text.isEmpty, text.count <= 160, links.count < 256 else {
                    bad = true; parser.abortParsing(); return
                }
                links.append(Link(href: href, label: text))
                self.linkDepth = nil; self.href = nil; label = ""
            }
            if let depth = tocDepth {
                if name == "li", stack.count == depth + 2, !itemLink {
                    bad = true; parser.abortParsing(); return
                }
                if depth == stack.count { tocDepth = nil }
            }
            stack.removeLast()
        }

        func parser(_ parser: XMLParser, foundInternalEntityDeclarationWithName name: String, value: String?) {
            bad = true; parser.abortParsing()
        }

        func parser(_ parser: XMLParser, foundExternalEntityDeclarationWithName name: String,
                    publicID: String?, systemID: String?) {
            bad = true; parser.abortParsing()
        }
    }
}
