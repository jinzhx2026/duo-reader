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
