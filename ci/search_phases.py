from pathlib import Path

def instrument(inject):
    inject("CollectionPassages", "    func search(_ phrase:", """
    private(set) var breakdown = [UInt64]()
    func search(_ phrase:""")
    inject("CollectionPassages", "        var unavailable = 0", """
        let metaStart = DispatchTime.now().uptimeNanoseconds
        var unavailable = 0""")
    inject("CollectionPassages", "        let matches: [Match] = try db.find(phrase).compactMap { hit in", """
        let scanStart = DispatchTime.now().uptimeNanoseconds
        let hits = try db.find(phrase)
        let assembleStart = DispatchTime.now().uptimeNanoseconds
        let matches: [Match] = try hits.compactMap { hit in""")
    inject("CollectionPassages", "        return (matches, unavailable)", """
        let end = DispatchTime.now().uptimeNanoseconds
        breakdown = [scanStart - metaStart, assembleStart - scanStart, end - assembleStart]
        return (matches, unavailable)""")
    inject("CollectionStore", "            var times = [UInt64]()", """
            var times = [UInt64]()
            var samples = [[UInt64]]()""")
    inject("CollectionStore", "                try check(failed == 0 && matches.count == 1)", """
                try check(failed == 0 && matches.count == 1)
                let stages = await passageWorker.breakdown
                try check(stages.count == 3)
                samples.append(stages.map { $0 / 1000 })
                let lines = try await originalPassage(matches[0])
                try check(lines[117] == matches[0].text)""")
    inject("CollectionStore", r" median=\(times.sorted()[2])", r" median=\(times.sorted()[2]) metaScanAssembleUs=\(samples)")
    inject("CollectionStore", "        try check(dbSize > 0)", r"""
        try check(dbSize > 0 && stats.bytes == 2757715)
        guard let file = passageSources?[target.storageKey]?.file else { throw PassageIndex.Failure.invalidInput }
        let saved = try Data(contentsOf: file)
        let old = try await searchPassages("雾灯")
        try check(old.0.count == 1)
        var changed = saved
        changed[changed.count - 1] ^= 1
        try changed.write(to: file, options: .atomic)
        var rejected = false
        do { _ = try await originalPassage(old.0[0]) } catch { rejected = true }
        try check(rejected)
        for term in ["雾灯", "OrbitLanternAcrossTheReef"] {
            let stale = try await searchPassages(term)
            try check(stale.0.isEmpty && stale.1 == 1)
        }
        try saved.write(to: file, options: .atomic)
        retryPassages()
        guard let repair = passageTask else { throw PassageIndex.Failure.invalidInput }
        let failures = await repair.value
        try check(failures == 0)
        for term in ["雾灯", "OrbitLanternAcrossTheReef"] {
            let restored = try await searchPassages(term)
            try check(restored.1 == 0 && restored.0.count == 1 && restored.0[0].hit.book == target.storageKey)
        }
        log += " original=verified stale=refused repair=verified"
        """)

    # Keep the old path callable only inside this temporary test build.
    inject("PassageIndex", "func find(_ phrase: String, limit: Int = 100)",
           "func find(_ phrase: String, limit: Int = 100, reference: Bool = false)")
    inject("PassageIndex", "let prefilter = short &&", "let prefilter = !reference && short &&")
    inject("CollectionStore", "        let dbSize = try db.resourceValues", r"""
        let comparison = try await Task.detached(priority: .utility) { [db] in
            let store = try PassageIndex(file: db)
            var report = ""
            for term in ["雾灯", "海马", "波光", "OrbitLanternAcrossTheReef"] {
                var reference = [UInt64]()
                var candidate = [UInt64]()
                for trial in 0..<6 {
                    var first: [PassageIndex.Hit]?
                    for old in (trial.isMultiple(of: 2) ? [true, false] : [false, true]) {
                        let start = DispatchTime.now().uptimeNanoseconds
                        let hits = try store.find(term, reference: old)
                        let elapsed = (DispatchTime.now().uptimeNanoseconds - start) / 1000
                        if old { reference.append(elapsed) } else { candidate.append(elapsed) }
                        let expected = term == "波光" ? 100 : (term == "海马" ? 0 : 1)
                        guard hits.count == expected, first == nil || first == hits else {
                            throw PassageIndex.Failure.invalidInput
                        }
                        first = hits
                    }
                }
                report += " \(term)RefUs=\(reference) candidateUs=\(candidate)"
            }
            let temp = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
            defer { try? FileManager.default.removeItem(at: temp) }
            let tiny = try PassageIndex(file: temp)
            try tiny.replace(book: "b", revision: "1", paragraphs: ["⚓雾灯雾灯", "😀海", "a%b_","e\u{301}", "é", "ABab"])
            try tiny.replace(book: "a", revision: "2", paragraphs: ["雾灯", "海", "😀", "AB"])
            for word in ["雾灯", "海", "😀海", "😀", "AB", "ab", "%", "_", "e\u{301}", "é", "\u{301}", "\u{0}", " "] {
                for limit in [1, 100] {
                    guard try tiny.find(word, limit: limit) == tiny.find(word, limit: limit, reference: true)
                    else { throw PassageIndex.Failure.invalidInput }
                }
            }
            return report + " paired=verified"
        }.value
        log += comparison
        let dbSize = try db.resourceValues""")
