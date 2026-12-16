import CoreText
import UIKit

/// Offsets use Core Text's UTF-16 units. A changed revision must match a
/// unique passage with context before a saved note can be moved.
struct PassageLocation: Codable {
    let edition: String
    let chapter: String
    let revision: String
    let offset: Int
    let quote: String
    let before: String
    let after: String

    init?(edition: String, chapter: String, revision: String, text: String, selection: NSRange) {
        guard selection.length > 0, let range = Range(selection, in: text) else { return nil }
        self.edition = edition
        self.chapter = chapter
        self.revision = revision
        offset = selection.location
        quote = String(text[range])
        before = String(text[..<range.lowerBound].suffix(16))
        after = String(text[range.upperBound...].prefix(16))
    }

    func resolve(edition: String, chapter: String, revision: String, text: String) -> NSRange? {
        guard self.edition == edition, self.chapter == chapter, !quote.isEmpty else { return nil }
        let needle = before + quote + after
        let span = needle.utf16.count
        let prefix = before.utf16.count
        func selection(_ start: Int) -> NSRange? {
            let result = NSRange(location: start + prefix, length: quote.utf16.count)
            return Range(result, in: text) == nil ? nil : result
        }
        if revision == self.revision, offset >= prefix, offset - prefix <= text.utf16.count - span,
           let match = Range(NSRange(location: offset - prefix, length: span), in: text),
           text[match].utf16.elementsEqual(needle.utf16) {
            return selection(offset - prefix)
        }
        guard let first = text.range(of: needle, options: .literal),
              text.range(of: needle, options: [.literal, .backwards]) == first else { return nil }
        return selection(first.lowerBound.utf16Offset(in: text))
    }
}

/// The visible range and the printed lines come from the very same frame.
struct ChapterPagination {
    let pages: [NSRange]
    let size: CGSize
    private let setter: CTFramesetter
    private let path: CGPath

    init?(_ text: NSAttributedString, size: CGSize) {
        guard text.length > 0, size.width.isFinite, size.height.isFinite,
              size.width > 0, size.height > 0 else { return nil }
        let setter = CTFramesetterCreateWithAttributedString(text)
        let path = CGPath(rect: CGRect(origin: .zero, size: size), transform: nil)
        var pages = [NSRange]()
        var start = 0
        let original = text.string
        while start < text.length {
            let frame = CTFramesetterCreateFrame(setter, CFRange(location: start, length: 0), path, nil)
            let visible = CTFrameGetVisibleStringRange(frame)
            guard visible.location == start, visible.length > 0 else { return nil }
            let range = NSRange(location: start, length: visible.length)
            guard Range(range, in: original) != nil else { return nil }
            pages.append(range)
            start += visible.length
        }
        self.setter = setter
        self.path = path
        self.size = size
        self.pages = pages
    }

    func page(at offset: Int) -> Int? {
        pages.firstIndex { NSLocationInRange(offset, $0) }
    }

    func frame(_ page: Int) -> CTFrame {
        CTFramesetterCreateFrame(setter, CFRange(location: pages[page].location, length: 0), path, nil)
    }
}
