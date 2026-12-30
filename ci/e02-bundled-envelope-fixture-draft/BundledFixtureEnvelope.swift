import Foundation

/// Linux-only isolated fixture format. No production schema, ownership or migration.
enum BundledFixtureEnvelope {
    enum Failure: String, Error {
        case bounds, digest, version, format, key, source, revision, baseline, record
    }
    private static let magic = Data("DUOFIX01".utf8)
    private static let cap = 1 << 18

    // Linux test digest only. Fixed executable, clean environment, no shell.
    // The enclosing fixture has a wall-clock timeout; no iOS dependency.
    static func digest(_ data: Data) throws -> Data {
        guard data.count <= cap else { throw Failure.bounds }
        let task = Process(), input = Pipe(), output = Pipe()
        task.executableURL = URL(fileURLWithPath: "/usr/bin/sha256sum")
        task.arguments = []
        task.environment = ["LC_ALL": "C"]
        task.standardInput = input
        task.standardOutput = output
        task.standardError = FileHandle.nullDevice
        try task.run()
        let writer = input.fileHandleForWriting, reader = output.fileHandleForReading
        defer { try? writer.close(); try? reader.close() }
        try writer.write(contentsOf: data)
        try writer.close()
        var result = Data()
        while let chunk = try reader.read(upToCount: 69 - result.count), !chunk.isEmpty {
            result.append(chunk)
            guard result.count <= 68 else { task.terminate(); throw Failure.digest }
        }
        task.waitUntilExit()
        guard task.terminationReason == .exit, task.terminationStatus == 0,
              result.count == 68, result.suffix(4) == Data("  -\n".utf8) else { throw Failure.digest }
        let hex = Array(result.prefix(64))
        func digit(_ c: UInt8) throws -> UInt8 {
            if c >= 48 && c <= 57 { return c - 48 }
            if c >= 97 && c <= 102 { return c - 87 }
            throw Failure.digest
        }
        var hash = Data()
        for i in stride(from: 0, to: 64, by: 2) {
            let hi = try digit(hex[i]), lo = try digit(hex[i + 1])
            hash.append((hi << 4) | lo)
        }
        return hash
    }

    private static func number(_ n: UInt64) -> Data {
        Data((0..<8).reversed().map { UInt8(truncatingIfNeeded: n >> ($0 * 8)) })
    }
    private static func frame(_ bytes: Data) -> Data { number(UInt64(bytes.count)) + bytes }
    struct Source {
        let key: String
        let identity: Data
        let pageCount: Int
        static func canonical(_ key: String) throws -> Source {
            let title: String, author: String, text: LibraryText
            switch key {
            case "reader.sample.mist": title = "雾港来信"; author = "林晚舟"; text = .harbor
            case "reader.sample.river": title = "长河落日"; author = "沈砚秋"; text = .river
            case "reader.sample.night": title = "夜行手记"; author = "苏蔓青"; text = .night
            case "reader.sample.hills": title = "纸上山河"; author = "陈汀洲"; text = .maps
            default: throw Failure.key
            }
            var bytes = Data("DUO-BUNDLED-SOURCE-1".utf8)
            for value in [key, title, author] { bytes.append(frame(Data(value.utf8))) }
            for group in [text.pages, text.subjects] {
                bytes.append(number(UInt64(group.count)))
                for value in group { bytes.append(frame(Data(value.utf8))) }
            }
            return Source(key: key, identity: try digest(bytes), pageCount: text.pages.count)
        }
    }
    struct Header {
        let version: UInt64
        let revision: UInt64
        let key: Data
        let sourceHash: Data
        let baselineHash: Data
        let current: Data
    }
    private struct Cursor {
        let bytes: Data
        var i = 0
        mutating func take(_ count: Int) throws -> Data {
            guard count >= 0, i <= bytes.count, count <= bytes.count - i else { throw Failure.bounds }
            defer { i += count }
            return Data(bytes[i..<(i + count)])
        }
        mutating func number() throws -> UInt64 {
            try take(8).reduce(UInt64(0)) { ($0 << 8) | UInt64($1) }
        }
        mutating func frame(max: Int) throws -> Data {
            let n = try number()
            guard n <= UInt64(max) else { throw Failure.bounds }
            return try take(Int(n))
        }
    }

    // Explicit test serialization. Allows negative-case construction; not an authority.
    static func wire(_ h: Header) -> Data {
        magic + number(h.version) + number(h.revision) + frame(h.key)
            + h.sourceHash + h.baselineHash + frame(h.current)
    }
    static func parse(_ data: Data) throws -> Header {
        guard data.count <= cap else { throw Failure.bounds }
        var c = Cursor(bytes: Data(data))
        guard try c.take(magic.count) == magic else { throw Failure.format }
        let version = try c.number()
        guard version == 1 else { throw Failure.version }
        let revision = try c.number()
        guard revision > 0 else { throw Failure.revision }
        let key = try c.frame(max: 64), source = try c.take(32), baseline = try c.take(32)
        let raw = try c.frame(max: cap)
        guard c.i == data.count else { throw Failure.format }
        return Header(version: version, revision: revision, key: key, sourceHash: source,
                      baselineHash: baseline, current: raw)
    }
    private static func strict(_ raw: Data, source: Source) throws -> ReadingRecord {
        guard let r = try? StrictReadingRecordJSON.readingRecord(from: raw),
              (0..<source.pageCount).contains(r.page),
              r.bookmarks.allSatisfy({ (0..<source.pageCount).contains($0) }),
              r.seen.allSatisfy({ (0..<source.pageCount).contains($0) }),
              r.notes.keys.allSatisfy({ (0..<source.pageCount).contains($0) })
        else { throw Failure.record }
        // Not complete note/source-quote/continuous-anchor admission.
        return r
    }

    struct Admitted {
        let header: Header
        let record: ReadingRecord
    }
    static func admit(_ raw: Data, legacy: Data, backup: Data, key: String) throws -> Admitted {
        let h = try parse(raw), source = try Source.canonical(key)
        guard h.key == Data(source.key.utf8) else { throw Failure.key }
        guard h.sourceHash == source.identity else { throw Failure.source }
        guard backup == legacy, h.baselineHash == (try digest(backup)) else { throw Failure.baseline }
        _ = try strict(backup, source: source)
        if h.revision == 1 && h.current != backup { throw Failure.revision }
        // For revision >1 this establishes structural consistency, not history
        // or a rollback lower bound independent of the current file.
        return Admitted(header: h, record: try strict(h.current, source: source))
    }
}
