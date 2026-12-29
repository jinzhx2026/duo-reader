import Foundation

/// Dormant read-only admission for imported ReadingRecord bytes.
/// Deliberately limited to this record's JSON integer schema and literal UTF-8.
/// No Foundation JSON dictionary, String equality for values, or fallback repair.
enum StrictReadingRecordJSON {
    enum Failure: Error, Equatable {
        case malformed, duplicateMember, ambiguousMember, unsupportedInteger
        case resourceLimit, schemaMismatch, duplicateSetMember, lossyRoundTrip
    }

    // Admission bounds are conservative, not a product content limit.
    // A caller must retain all rejected Data; do not truncate or recreate it.
    private static let maximumBytes = 64 << 20
    private static let maximumDepth = 32
    private static let maximumNodes = 2_000_000

    private indirect enum Node: Equatable {
        case object([Data: Node])
        case array([Node])
        case string(Data)
        case integer(Int)
        case boolean(Bool)
        case null
    }

    private struct Parser {
        let bytes: [UInt8]
        var cursor = 0
        var remaining = StrictReadingRecordJSON.maximumNodes
        var peek: UInt8? { cursor < bytes.count ? bytes[cursor] : nil }

        mutating func eat(_ byte: UInt8) -> Bool {
            guard peek == byte else { return false }
            cursor += 1
            return true
        }

        mutating func require(_ byte: UInt8) throws {
            guard eat(byte) else { throw Failure.malformed }
        }

        mutating func space() {
            while let b = peek, b == 0x20 || b == 0x09 || b == 0x0A || b == 0x0D {
                cursor += 1
            }
        }

        mutating func literal(_ token: [UInt8]) throws {
            for byte in token { try require(byte) }
        }

        mutating func hexQuad() throws -> UInt32 {
            var value: UInt32 = 0
            for _ in 0..<4 {
                guard let byte = peek else { throw Failure.malformed }
                cursor += 1
                let digit: UInt8
                switch byte {
                case 0x30...0x39: digit = byte - 0x30
                case 0x41...0x46: digit = byte - 0x41 + 10
                case 0x61...0x66: digit = byte - 0x61 + 10
                default: throw Failure.malformed
                }
                value = (value << 4) | UInt32(digit)
            }
            return value
        }

        mutating func quoted() throws -> Data {
            try require(0x22)
            var decoded: [UInt8] = []
            while let byte = peek {
                cursor += 1
                switch byte {
                case 0x22:
                    // Reject malformed UTF-8, including overlong encodings and
                    // encoded surrogates. Never use String(decoding:as:) here.
                    guard let strict = String(bytes: decoded, encoding: .utf8),
                          strict.utf8.elementsEqual(decoded) else { throw Failure.malformed }
                    return Data(decoded)
                case 0x5C:
                    guard let escape = peek else { throw Failure.malformed }
                    cursor += 1
                    switch escape {
                    case 0x22, 0x5C, 0x2F: decoded.append(escape)
                    case 0x62: decoded.append(0x08)
                    case 0x66: decoded.append(0x0C)
                    case 0x6E: decoded.append(0x0A)
                    case 0x72: decoded.append(0x0D)
                    case 0x74: decoded.append(0x09)
                    case 0x75:
                        let first = try hexQuad()
                        let code: UInt32
                        if (0xD800...0xDBFF).contains(first) {
                            try require(0x5C)
                            try require(0x75)
                            let second = try hexQuad()
                            guard (0xDC00...0xDFFF).contains(second) else { throw Failure.malformed }
                            code = 0x10000 + ((first - 0xD800) << 10) + (second - 0xDC00)
                        } else {
                            guard !(0xDC00...0xDFFF).contains(first) else { throw Failure.malformed }
                            code = first
                        }
                        guard let scalar = UnicodeScalar(code) else { throw Failure.malformed }
                        decoded.append(contentsOf: String(scalar).utf8)
                    default: throw Failure.malformed
                    }
                case 0x00...0x1F: throw Failure.malformed
                default: decoded.append(byte)
                }
            }
            throw Failure.malformed
        }

        func digit(_ byte: UInt8) -> Bool { (0x30...0x39).contains(byte) }

        mutating func integer() throws -> Int {
            let start = cursor
            _ = eat(0x2D)
            guard let first = peek, digit(first) else { throw Failure.malformed }
            if first == 0x30 {
                cursor += 1
                if let next = peek, digit(next) { throw Failure.unsupportedInteger }
            } else {
                while let next = peek, digit(next) { cursor += 1 }
            }
            if let next = peek, next == 0x2E || next == 0x65 || next == 0x45 {
                throw Failure.unsupportedInteger
            }
            // JSONEncoder emits decimal Ints, not floating-point/exponent
            // tokens or -0, and Int round-trip must be exactly lossless.
            guard let token = String(bytes: bytes[start..<cursor], encoding: .utf8),
                  let result = Int(token), String(result) == token else {
                throw Failure.unsupportedInteger
            }
            return result
        }

        mutating func object(depth: Int) throws -> Node {
            try require(0x7B)
            space()
            var members: [Data: Node] = [:]
            // Swift String's canonical-equivalence relation is stricter than
            // literal JSON key identity. This schema has only fixed ASCII
            // member names and decimal Int annotation indices: two distinct
            // UTF-8 keys that compare equal as String are ambiguous, not merged.
            var swiftKeys = Set<String>()
            if eat(0x7D) { return .object(members) }
            while true {
                space()
                let name = try quoted()
                guard members[name] == nil else { throw Failure.duplicateMember }
                guard let key = String(data: name, encoding: .utf8),
                      swiftKeys.insert(key).inserted else { throw Failure.ambiguousMember }
                space()
                try require(0x3A)
                let item = try value(depth: depth + 1)
                members[name] = item
                space()
                if eat(0x7D) { return .object(members) }
                try require(0x2C)
            }
        }

        mutating func array(depth: Int) throws -> Node {
            try require(0x5B)
            space()
            var items: [Node] = []
            if eat(0x5D) { return .array(items) }
            while true {
                let item = try value(depth: depth + 1)
                items.append(item)
                space()
                if eat(0x5D) { return .array(items) }
                try require(0x2C)
            }
        }

        mutating func value(depth: Int) throws -> Node {
            guard depth <= StrictReadingRecordJSON.maximumDepth, remaining > 0 else {
                throw Failure.resourceLimit
            }
            remaining -= 1
            space()
            guard let next = peek else { throw Failure.malformed }
            switch next {
            case 0x7B: return try object(depth: depth)
            case 0x5B: return try array(depth: depth)
            case 0x22: return .string(try quoted())
            case 0x2D, 0x30...0x39: return .integer(try integer())
            case 0x74:
                try literal([0x74, 0x72, 0x75, 0x65])
                return .boolean(true)
            case 0x66:
                try literal([0x66, 0x61, 0x6C, 0x73, 0x65])
                return .boolean(false)
            case 0x6E:
                try literal([0x6E, 0x75, 0x6C, 0x6C])
                return .null
            default: throw Failure.malformed
            }
        }
    }

    private static func normalForm(_ data: Data) throws -> Node {
        guard data.count <= maximumBytes else { throw Failure.resourceLimit }
        var parser = Parser(bytes: Array(data))
        let value = try parser.value(depth: 0)
        parser.space()
        guard parser.peek == nil else { throw Failure.malformed }
        guard case .object(var fields) = value else { throw Failure.schemaMismatch }
        // The only dynamic-key dictionary in this schema is annotations:
        // [Int: ReadingAnnotation]. Reject typed aliases such as "01" and
        // "1" *before* JSONDecoder can map both to one integer key.
        if let stored = fields[Data("annotations".utf8)] {
            switch stored {
            case .object(let notes):
                for name in notes.keys {
                    guard let key = String(data: name, encoding: .utf8),
                          let number = Int(key), String(number) == key else {
                        throw Failure.schemaMismatch
                    }
                }
            case .null:
                break // Field presence will fail the round-trip if discarded.
            default:
                throw Failure.schemaMismatch
            }
        }
        // Only synthesized top-level Set<Int> fields may reorder.
        // All text, ordered arrays, nested keys and field presence are exact.
        for field in ["bookmarks", "visited"] {
            let name = Data(field.utf8)
            guard let stored = fields[name] else { continue }
            guard case .array(let items) = stored else { throw Failure.schemaMismatch }
            var integers: [Int] = []
            for item in items {
                guard case .integer(let number) = item else { throw Failure.schemaMismatch }
                integers.append(number)
            }
            guard Set(integers).count == integers.count else { throw Failure.duplicateSetMember }
            fields[name] = .array(integers.sorted().map { .integer($0) })
        }
        return .object(fields)
    }

    /// Decode only after lexically validating all members, including those
    /// JSONDecoder would otherwise ignore. No writes, migration, or range clamp.
    static func readingRecord(from data: Data) throws -> ReadingRecord {
        let before = try normalForm(data)
        let record: ReadingRecord
        let encoded: Data
        do {
            record = try JSONDecoder().decode(ReadingRecord.self, from: data)
            encoded = try JSONEncoder().encode(record)
        } catch {
            throw Failure.schemaMismatch
        }
        guard before == (try normalForm(encoded)) else { throw Failure.lossyRoundTrip }
        return record
    }
}
