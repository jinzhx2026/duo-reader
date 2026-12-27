import Foundation

// Synthetic TXT-only parser adapter. The exact production VolumeSnapshot
// reads/hashes bytes and passes them here; no real EPUB/parser claim.
// The test-only observer operates on already supplied bytes before decoding.
struct ImportedBook {
    enum Failure: Error { case invalid, tooLarge }
    let paragraphs: [String]
    let wordHeadings: [Int: Int] = [:]
    private static let lock = NSLock()
    private static var observer: ((Data, URL) throws -> Void)?
    static func setObserver(_ body: ((Data, URL) throws -> Void)?) {
        lock.lock(); defer { lock.unlock() }
        observer = body
    }
    static func openSnapshot(_ bytes: Data, named url: URL) throws -> ImportedBook {
        guard url.pathExtension == "txt" else { throw Failure.invalid }
        lock.lock(); let observe = observer; lock.unlock()
        try observe?(bytes, url)
        guard let text = String(data: bytes, encoding: .utf8), !text.isEmpty else { throw Failure.invalid }
        let lines = text.split(separator: "\n", omittingEmptySubsequences: true).map(String.init)
        guard !lines.isEmpty else { throw Failure.invalid }
        return ImportedBook(paragraphs: lines)
    }
}
