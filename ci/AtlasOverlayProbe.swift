import Foundation
import CryptoKit

@MainActor
enum AtlasOverlayProbe {
    static func run(_ store: CollectionStore) async {
        let phases = ["decisionSeed", "decisionRestart", "decisionFinal"]
        guard let phase = phases.first(where: { ProcessInfo.processInfo.arguments.contains("-" + $0) }) else { return }
        let report = URL.documentsDirectory.appendingPathComponent(phase + ".txt")
        do {
            try await exercise(store, phase)
            try "F04 OVERLAY PASS \(phase) pid=\(ProcessInfo.processInfo.processIdentifier)"
                .write(to: report, atomically: true, encoding: .utf8)
        } catch {
            try? "FAIL \(phase) \(error)".write(to: report, atomically: true, encoding: .utf8)
        }
    }

    private static func exercise(_ store: CollectionStore, _ phase: String) async throws {
        func check(_ ok: Bool, _ line: Int = #line) throws {
            if !ok { throw NSError(domain: "AtlasOverlayProbe", code: line) }
        }
        let left = ["番茄又称西红柿。", "光合作用的英文是 photosynthesis。", "苹果是一种水果。"]
        let right = ["西红柿又称番茄。", "Photosynthesis means 光合作用。", "苹果是一家科技公司。"]
        let fixtures = [
            ("甲", left, ["番茄", "光合作用", "苹果"]),
            ("乙", right, ["西红柿", "Photosynthesis", "苹果"]),
            ("丙", [left[0], "苹果成熟了。"], ["番茄", "苹果"]),
            ("丁", [right[0], "秋日。"], ["西红柿", "秋日"])
        ]
        let file = store.citationDecisionFile
        try check(file.deletingLastPathComponent().lastPathComponent == "IsolatedF04Invalid")
        if phase == "decisionSeed" {
            var books = [OwnedVolume]()
            for (name, lines, terms) in fixtures {
                let bytes = Data(lines.joined(separator: "\n").utf8)
                let id = SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
                let book = OwnedVolume(id: id, title: name, author: "自编", file: id + ".txt",
                                       source: nil, hints: "", group: "inbox", manual: false)
                let url = store.url(book)
                try bytes.write(to: url, options: .withoutOverwriting)
                let snapshot = try VolumeSnapshot.open(.init(digest: id, file: url))
                var record = ReadingRecord()
                record.paragraphCount = lines.count
                record.page = 1
                for i in lines.indices {
                    snapshot.capture(i, key: book.storageKey, quote: lines[i], terms: [terms[i]], into: &record)
                }
                record.save(key: book.storageKey, store: .standard)
                books.append(book)
            }
            try check(store.change { $0.volumes.append(contentsOf: books) })
        }
        let books = store.index.volumes
        let defaults = UserDefaults.standard
        let before = books.map { defaults.data(forKey: $0.storageKey) }
        let sources = books.compactMap { book in
            ReadingSource.imported(key: book.storageKey, title: book.title,
                record: ReadingRecord.load(key: book.storageKey, count: Int.max, store: defaults), vocabulary: [])
        }
        let graph = KnowledgeMap(sources)
        let original = AtlasPresentation(graph)
        let candidates = await CitationReview.review(in: store)
        typealias Pair = CitationReview.Suggestion
        func pair(_ relation: CitationReview.Relation, _ a: String = "甲", _ b: String = "乙") throws -> Pair {
            guard let found = candidates.first(where: {
                $0.relation == relation && $0.left.title == a && $0.right.title == b
            }) else { throw NSError(domain: "Missing pair", code: #line) }
            return found
        }
        let alias = try pair(.alias)
        let translation = try pair(.translation)
        let apple = try pair(.distinguish)
        let opposite = try pair(.alias, "丙", "丁")
        let crossings = [try pair(.alias, "甲", "丁"), try pair(.alias, "丙", "乙")]
        guard let a = books.first(where: { $0.title == "甲" }),
              let b = books.first(where: { $0.title == "乙" }) else { throw NSError(domain: "Seed", code: #line) }
        func identity(_ view: AtlasPresentation) -> [String] {
            view.groups.flatMap(\.members).map {
                $0.term + "|" + $0.passage.address.id + "|" + $0.passage.original
            }.sorted()
        }
        func verify(_ pairs: [Pair]) async throws {
            let projected = await store.atlasPresentation(graph)
            try check(identity(projected) == identity(original))
            try check(Set(projected.groups.compactMap(\.manual)) == Set(pairs))
            for pair in pairs {
                let groups = projected.groups.filter { $0.manual == pair }
                if pair.relation == .distinguish {
                    try check(groups.count == 2 && groups.allSatisfy { $0.members.count == 1 })
                    try check(projected.groups.contains { $0.manual == nil && $0.members.contains {
                        $0.term == "苹果" && $0.passage.book == "丙"
                    } })
                } else {
                    try check(groups.count == 1 && groups[0].members.count == 2)
                }
            }
            if pairs.isEmpty {
                try check(projected.groups.map { $0.members.map(\.term) } == original.groups.map { $0.members.map(\.term) })
            }
        }
        func reject(_ action: AtlasDisplayAction?, _ target: Pair) async throws {
            let bytes = try? Data(contentsOf: file)
            do {
                try await store.setAtlasDisplay(action, for: target, in: graph)
                try check(false)
            } catch is CollectionStore.CitationDecisionError { }
            try check((try? Data(contentsOf: file)) == bytes)
        }
        let all = [alias, translation, apple, opposite]
        switch phase {
        case "decisionSeed":
            try await reject(.join, alias)
            for candidate in candidates { try await store.setCitationConfirmed(true, for: candidate) }
            try await verify([])
            try await reject(.join, apple)
            try await reject(.separate, translation)
            try await store.setAtlasDisplay(.join, for: alias, in: graph)
            try await store.setAtlasDisplay(.join, for: translation, in: graph)
            try await store.setAtlasDisplay(.separate, for: apple, in: graph)
            try await store.setAtlasDisplay(.join, for: opposite, in: graph)
            try await verify(all)
            for cross in crossings { try await reject(.join, cross) }
            try await verify(all)
        case "decisionRestart":
            try await verify(all)
            let saved = try Data(contentsOf: file)
            let url = store.url(a)
            let bytes = try Data(contentsOf: url)
            try Data("错误版本".utf8).write(to: url, options: .atomic)
            try await verify([opposite])
            try await reject(nil, alias)
            try bytes.write(to: url, options: .atomic)
            try check(store.archive([b.id]))
            try await verify([opposite])
            try await reject(.join, translation)
            try check(store.recover([b.id]))
            try await verify(all)
            try check(try Data(contentsOf: file) == saved)
            try await store.setAtlasDisplay(nil, for: translation, in: graph)
            try await store.setAtlasDisplay(nil, for: apple, in: graph)
            try check(try await store.citationConfirmed(translation))
            try check(try await store.citationConfirmed(apple))
            try await store.setCitationConfirmed(false, for: alias)
            try await store.setCitationConfirmed(true, for: alias)
            try await verify([opposite])
        default:
            try await verify([opposite])
            try await store.setAtlasDisplay(nil, for: opposite, in: graph)
            try await verify([])
            let saved = try Data(contentsOf: file)
            let broken = Data("invalid".utf8)
            try broken.write(to: file, options: .atomic)
            try await verify([])
            do {
                try await store.setAtlasDisplay(.join, for: alias, in: graph)
                try check(false)
            } catch is DecodingError { }
            try check(try Data(contentsOf: file) == broken)
            try saved.write(to: file, options: .atomic)
        }
        try check(books.map { defaults.data(forKey: $0.storageKey) } == before)
        try check(identity(AtlasPresentation(KnowledgeMap(sources))) == identity(original))
    }
}
