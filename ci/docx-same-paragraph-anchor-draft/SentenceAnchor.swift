import Foundation

/// Pure source-identity gate. The caller must independently verify the native
/// renderer's source mapping and actually restore this byte; this cannot locate pixels.
enum SentenceAnchor {
    static let keySuffix = ".sentenceAnchor.v1"
    static let maxRecordBytes = 4096
    struct Record: Codable, Equatable {
        let version: UInt8
        let ownedKey: String
        let semanticRevision: String // digest of exact ordered, length-framed UTF-8 source rows
        let row: Int
        let start: Int
        let end: Int
        let point: Int
    }
    enum Plan: Equatable {
        case empty
        case citation(Int)
        case paragraph(Int)
        case exact(Record)
    }
    static func decode(_ data: Data?) -> Record? {
        guard let data, data.count <= maxRecordBytes else { return nil }
        return try? JSONDecoder().decode(Record.self, from: data)
    }
    static func plan(
        rows: [String], originalPart: (row: Int, start: Int, end: Int)?,
        ownedKey: String, semanticRevision: String, legacy: Int, citation: Int?,
        exactMappingVerified: Bool, record: Record?
    ) -> Plan {
        guard !rows.isEmpty else { return .empty }
        func clamp(_ index: Int) -> Int { min(max(0, index), rows.count - 1) }
        if let citation { return .citation(clamp(citation)) }
        let baseline = clamp(legacy)
        let fallback: Plan = .paragraph(baseline)
        guard exactMappingVerified, let record, let originalPart,
              record.version == 1, record.ownedKey == ownedKey,
              !semanticRevision.isEmpty, record.semanticRevision == semanticRevision,
              record.row == baseline, originalPart.row == record.row,
              originalPart.start == record.start, originalPart.end == record.end,
              record.start >= 0, record.start <= record.point, record.point < record.end else { return fallback }
        let text = rows[baseline]
        guard record.end <= text.utf8.count else { return fallback }
        let targets = Set([record.start, record.point, record.end])
        var hits: Set<Int> = []
        var offset = 0
        // Character iteration preserves original UTF-8 bytes without normalization.
        // A byte on an internal scalar boundary is not sufficient (e.g. e + combining mark).
        if targets.contains(offset) { hits.insert(offset) }
        for character in text {
            offset += String(character).utf8.count
            if targets.contains(offset) { hits.insert(offset) }
            if offset >= record.end { break }
        }
        return hits == targets ? .exact(record) : fallback
    }
}
