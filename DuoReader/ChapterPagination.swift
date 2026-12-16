import CoreText
import UIKit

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
