import Foundation

/// Linux-fixture envelope for the actual ReadingRecord bytes plus the actual
/// strict PDF anchor field projection. Never migrates UserDefaults or PDFKit.
struct IsolatedPDFPairEnvelope {
    enum Fault: Error { case frame, identity, bounds, mismatch, intent }
    private static let magic = Array("DUOPDF1\n".utf8)
    private static let header = 8 + 64 + 4 + 4
    private static let cap = 1 << 20
    let sourceDigest: String
    let primary: Data
    let sidecar: Data
    let record: ReadingRecord
    let anchor: StrictReadingRecordJSON.PDFAnchorFields

    private init(sourceDigest: String, primary: Data, sidecar: Data,
                 record: ReadingRecord, anchor: StrictReadingRecordJSON.PDFAnchorFields) {
        self.sourceDigest = sourceDigest
        self.primary = primary
        self.sidecar = sidecar
        self.record = record
        self.anchor = anchor
    }

    private static func digestBytes(_ digest: String) throws -> [UInt8] {
        let bytes = Array(digest.utf8)
        guard bytes.count == 64, bytes.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) })
        else { throw Fault.identity }
        return bytes
    }

    static func admit(primary: Data, sidecar: Data, expectedDigest: String,
                      pageCount: Int, lineCount: Int?) throws -> Self {
        _ = try digestBytes(expectedDigest)
        guard !primary.isEmpty, !sidecar.isEmpty, sidecar.count <= (16 << 10),
              primary.count <= cap - header - sidecar.count, pageCount > 0,
              lineCount == nil || lineCount! >= 0 else { throw Fault.bounds }
        let record = try StrictReadingRecordJSON.readingRecord(from: primary)
        let anchor = try StrictReadingRecordJSON.pdfAnchorFields(from: sidecar)
        guard (0..<pageCount).contains(record.page), (0..<pageCount).contains(anchor.page),
              (16...34).contains(anchor.points) else { throw Fault.bounds }
        guard record.page == anchor.page else { throw Fault.mismatch }
        if let line = anchor.line {
            guard let lineCount, (0..<lineCount).contains(line) else { throw Fault.bounds }
        }
        return Self(sourceDigest: expectedDigest, primary: primary, sidecar: sidecar,
                    record: record, anchor: anchor)
    }

    private static func bytes32(_ length: Int) -> [UInt8] {
        let n = UInt32(length)
        return [UInt8((n >> 24) & 255), UInt8((n >> 16) & 255),
                UInt8((n >> 8) & 255), UInt8(n & 255)]
    }

    func frame() throws -> Data {
        var result = Data(Self.magic)
        result.append(contentsOf: try Self.digestBytes(sourceDigest))
        result.append(contentsOf: Self.bytes32(primary.count))
        result.append(contentsOf: Self.bytes32(sidecar.count))
        result.append(primary)
        result.append(sidecar)
        return result
    }

    static func decode(_ raw: Data, expectedDigest: String,
                       pageCount: Int, lineCount: Int?) throws -> Self {
        let identity = try digestBytes(expectedDigest)
        guard raw.count >= header, raw.count <= cap else { throw Fault.frame }
        let bytes = Array(raw)
        guard bytes[0..<8].elementsEqual(magic) else { throw Fault.frame }
        guard bytes[8..<72].elementsEqual(identity) else { throw Fault.identity }
        func length(_ offset: Int) -> Int {
            Int(bytes[offset..<offset+4].reduce(UInt32(0)) { ($0 << 8) | UInt32($1) })
        }
        let p = length(72), s = length(76)
        guard p > 0, s > 0, s <= (16 << 10), p <= bytes.count - header,
              s == bytes.count - header - p else { throw Fault.frame }
        let result = try admit(primary: Data(bytes[header..<header+p]),
                               sidecar: Data(bytes[header+p..<bytes.count]),
                               expectedDigest: expectedDigest, pageCount: pageCount,
                               lineCount: lineCount)
        guard try result.frame() == raw else { throw Fault.frame }
        return result
    }

    /// Presentation changes preserve the exact original primary bytes.
    func presentation(sidecar newSidecar: Data, pageCount: Int,
                      lineCount: Int?) throws -> Self {
        try Self.admit(primary: primary, sidecar: newSidecar, expectedDigest: sourceDigest,
                       pageCount: pageCount, lineCount: lineCount)
    }

    /// Existing typed page selection semantics only, no new caller authority:
    /// preserve every other decoded ReadingRecord field and visit only target.
    /// Lexical primary bytes are supplied by a separately reviewed caller.
    func selection(primary newPrimary: Data, sidecar newSidecar: Data,
                   target: Int, pageCount: Int, lineCount: Int?) throws -> Self {
        guard (0..<pageCount).contains(target) else { throw Fault.bounds }
        var expected = record
        expected.page = target
        expected.visit(ReadingWindow(count: pageCount, spread: false, anchor: target))
        let next = try Self.admit(primary: newPrimary, sidecar: newSidecar,
                                  expectedDigest: sourceDigest, pageCount: pageCount,
                                  lineCount: lineCount)
        guard next.record == expected, next.anchor.page == target else { throw Fault.intent }
        // Stock select clears line when moving to a different page.
        if target != record.page {
            guard next.anchor.line == nil else { throw Fault.intent }
        } else {
            guard next.anchor.line == anchor.line else { throw Fault.intent }
        }
        // Stock selection preserves presentation preferences.
        guard next.anchor.reflow == anchor.reflow, next.anchor.points == anchor.points
        else { throw Fault.intent }
        return next
    }
}
