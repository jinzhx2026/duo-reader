import Foundation

// Read-only glossary. No graph edits or model inference.
// Accept only complete, affirmative glossary entries in the controlled format.
struct CitationReview {
    struct Book {
        let title: String
        let revision: String
        let paragraphs: [String]
    }
    struct Evidence: Codable, Hashable {
        let key, title, revision, sentence: String
        let paragraph: Int // zero-based, same convention as PassageIndex
    }
    enum Relation: String, Codable { case distinguish, alias, translation }
    struct Suggestion: Codable, Hashable {
        let relation: Relation
        let left, right: Evidence
    }

    static func proposals(_ books: [String: Book]) -> Set<Suggestion> {
        let glossary: [(String, String, Relation)] = [
            ("苹果是一种水果。", "苹果是一家科技公司。", .distinguish),
            ("番茄又称西红柿。", "西红柿又称番茄。", .alias),
            ("光合作用的英文是 photosynthesis。", "Photosynthesis means 光合作用。", .translation)
        ]
        var citations = [String: [Evidence]]()
        let accepted = Set(glossary.flatMap { [$0.0, $0.1] })
        for (key, book) in books where !key.isEmpty && !book.revision.isEmpty && !book.title.isEmpty {
            for (i, line) in book.paragraphs.enumerated() where accepted.contains(line) {
                citations[line, default: []].append(Evidence(key: key, title: book.title,
                    revision: book.revision, sentence: line, paragraph: i))
            }
        }
        var result = Set<Suggestion>()
        for (a, b, kind) in glossary {
            for left in citations[a] ?? [] {
                for right in citations[b] ?? [] where left.key != right.key {
                    result.insert(Suggestion(relation: kind, left: left, right: right))
                }
            }
        }
        return result
    }

    struct Snapshot {
        let key: String
        let revision: String
        let title: String
        let paragraphs: [String]
    }

    static func eligible(_ record: ReadingRecord, storedKey: String,
                         current: Snapshot) -> CitationReview.Book? {
        guard current.key == storedKey, current.key.hasPrefix("owned."),
              !current.title.isEmpty,
              current.revision == "import-1:" + String(storedKey.dropFirst(6)),
              storedKey.dropFirst(6).utf8.count == 64,
              storedKey.dropFirst(6).utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              record.paragraphCount == current.paragraphs.count else { return nil }
        // Keep the original indices. Never substitute notes, terms, unseen
        // paragraphs or a matching substring for the complete source line.
        var masked = Array(repeating: "", count: current.paragraphs.count)
        func accept(_ i: Int, _ quote: String) {
            guard masked.indices.contains(i), !quote.isEmpty,
                  current.paragraphs[i].utf8.elementsEqual(quote.utf8) else { return }
            masked[i] = current.paragraphs[i]
        }
        for e in record.extracts ?? [] where e.capturedRevision == current.revision { accept(e.index, e.text) }
        for (i, note) in record.notes where note.capturedRevision == current.revision { accept(i, note.quote) }
        guard masked.contains(where: { !$0.isEmpty }) else { return nil }
        return CitationReview.Book(title: current.title, revision: current.revision, paragraphs: masked)
    }

    // Reopen both sides for every navigation. Never call edition(for:),
    // the reader, a visit hook or any progress-writing API.
    @MainActor
    static func review(in store: CollectionStore, matching pair: Suggestion? = nil) async -> [Suggestion] {
        let keys = pair.map { Set([$0.left.key, $0.right.key]) }
        let volumes = store.index.volumes.filter { keys?.contains($0.storageKey) ?? true }
        guard volumes.count >= 2 else { return [] }
        let candidates = volumes.compactMap { volume -> (CollectionPassages.Source, String, Data)? in
            guard let data = UserDefaults.standard.data(forKey: volume.storageKey) else { return nil }
            return (CollectionPassages.Source(digest: volume.id, file: store.url(volume)), volume.title, data)
        }
        guard candidates.count >= 2 else { return [] }
        let work = Task.detached(priority: .userInitiated) { () -> [Suggestion] in
            var books = [String: Book]()
            for (source, title, data) in candidates {
                if Task.isCancelled { return [] }
                guard let record = try? JSONDecoder().decode(ReadingRecord.self, from: data),
                      record.extracts?.contains(where: { $0.capturedRevision == source.revision }) == true ||
                      record.notes.values.contains(where: { $0.capturedRevision == source.revision }),
                      let opened = try? VolumeSnapshot.open(source) else { continue }
                let current = Snapshot(key: source.key, revision: source.revision,
                                       title: title, paragraphs: opened.paragraphs)
                books[source.key] = eligible(record, storedKey: source.key, current: current)
            }
            let matches = proposals(books)
            if let pair { return matches.contains(pair) ? [pair] : [] }
            return matches.sorted {
                ($0.left.title, $0.right.title, $0.left.key, $0.right.key, $0.left.paragraph, $0.right.paragraph) <
                ($1.left.title, $1.right.title, $1.left.key, $1.right.key, $1.left.paragraph, $1.right.paragraph)
            }
        }
        let result = await withTaskCancellationHandler(operation: { await work.value }, onCancel: { work.cancel() })
        guard !Task.isCancelled,
              store.index.volumes.filter({ keys?.contains($0.storageKey) ?? true }) == volumes,
              candidates.allSatisfy({ UserDefaults.standard.data(forKey: $0.0.key) == $0.2 }) else { return [] }
        return result
    }
}
