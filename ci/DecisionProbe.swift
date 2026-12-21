import Foundation

@MainActor
enum DecisionProbe {
    static func run(_ store: CollectionStore) async {
        let phases = ["decisionSeed", "decisionRestart", "decisionFinal"]
        guard let phase = phases.first(where: { ProcessInfo.processInfo.arguments.contains("-" + $0) }) else { return }
        let report = URL.documentsDirectory.appendingPathComponent(phase + ".txt")
        do {
            try await exercise(store, phase)
            try "F04 DECISION PASS \(phase) pid=\(ProcessInfo.processInfo.processIdentifier)"
                .write(to: report, atomically: true, encoding: .utf8)
        } catch {
            try? "FAIL \(phase) \(error)".write(to: report, atomically: true, encoding: .utf8)
        }
    }

    private static func exercise(_ store: CollectionStore, _ phase: String) async throws {
        func check(_ ok: Bool, _ line: Int = #line) throws {
            if !ok { throw NSError(domain: "DecisionProbe", code: line) }
        }
        let file = store.citationDecisionFile
        try check(file.deletingLastPathComponent().lastPathComponent == "IsolatedF04Invalid")
        if phase == "decisionSeed" { try CitationFaultControls.seed(store) }
        let rows = await CitationReview.review(in: store)
        guard rows.count == 1, let pair = rows.first,
              let left = store.index.volumes.first(where: { $0.storageKey == pair.left.key }),
              let right = store.index.volumes.first(where: { $0.storageKey == pair.right.key })
        else { throw NSError(domain: "NoPair", code: #line) }
        let defaults = UserDefaults.standard
        let records = [left, right].map { defaults.data(forKey: $0.storageKey) }
        func unchanged() throws {
            try check(records == [left, right].map { defaults.data(forKey: $0.storageKey) })
            for item in [left, right] {
                try check(defaults.integer(forKey: item.storageKey + ".paragraph") == 1)
            }
        }
        func reject() async throws {
            do {
                _ = try await store.citationConfirmed(pair)
                try check(false)
            } catch CollectionStore.CitationDecisionError.unavailable { }
            for value in [false, true] {
                do {
                    try await store.setCitationConfirmed(value, for: pair)
                    try check(false)
                } catch CollectionStore.CitationDecisionError.unavailable { }
            }
        }
        func inode() throws -> UInt64 {
            let attrs = try FileManager.default.attributesOfItem(atPath: file.path)
            return (attrs[.systemFileNumber] as! NSNumber).uint64Value
        }
        switch phase {
        case "decisionSeed":
            try check(try await store.citationConfirmed(pair) == false)
            try check(!FileManager.default.fileExists(atPath: file.path))
            try check(store.archive([right.id]))
            try await reject()
            try check(store.recover([right.id]))
            try check(try await store.citationConfirmed(pair) == false)
            try check(!FileManager.default.fileExists(atPath: file.path))
            try await store.setCitationConfirmed(true, for: pair)
            let identity = try inode()
            try await store.setCitationConfirmed(true, for: pair)
            try check(try inode() == identity)
            let raw = try String(contentsOf: file, encoding: .utf8)
            try check(!raw.contains(pair.left.sentence) && !raw.contains(pair.right.sentence))
        case "decisionRestart":
            try check(try await store.citationConfirmed(pair))
            let identity = try inode()
            let saved = try Data(contentsOf: file)
            let url = store.url(left)
            let original = try Data(contentsOf: url)
            let changed = Data(base64Encoded: "__REPLACEMENT__")!
            try check(original.count == changed.count && original != changed)
            try changed.write(to: url, options: .atomic)
            try await reject()
            try original.write(to: url, options: .atomic)
            try check(try await store.citationConfirmed(pair))
            try check(store.archive([right.id]))
            try await reject()
            try check(store.recover([right.id]))
            try check(try await store.citationConfirmed(pair))
            try check(try inode() == identity)
            try check(try Data(contentsOf: file) == saved)
            try await store.setCitationConfirmed(false, for: pair)
            try check(try await store.citationConfirmed(pair) == false)
        default:
            try check(try await store.citationConfirmed(pair) == false)
            let empty = try Data(contentsOf: file)
            try check((try JSONSerialization.jsonObject(with: empty) as? [Any])?.isEmpty == true)
            let identity = try inode()
            try check(store.archive([right.id]))
            try await reject()
            try check(store.recover([right.id]))
            try check(try await store.citationConfirmed(pair) == false)
            try check(try inode() == identity)
            let invalid = Data("broken".utf8)
            try invalid.write(to: file, options: .atomic)
            do {
                try await store.setCitationConfirmed(true, for: pair)
                try check(false)
            } catch is DecodingError { }
            try check(try Data(contentsOf: file) == invalid)
            try empty.write(to: file, options: .atomic)
        }
        try unchanged()
        try check(await CitationReview.review(in: store) == [pair])
    }
}
