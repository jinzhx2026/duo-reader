
// CI-only. Appended to CollectionStore.swift in the disposable simulator build.
extension CollectionStore {
    func checkPassageLifecycle() async {
        let second = ProcessInfo.processInfo.arguments.contains("-verify")
        let result = URL.documentsDirectory.appending(path: second ? "verify.txt" : "seed.txt")
        do {
            try await exercisePassages(second)
            try "PASS pid=\(ProcessInfo.processInfo.processIdentifier) verify=\(second)".write(to: result, atomically: true, encoding: .utf8)
        } catch {
            try? "FAIL \(error)".write(to: result, atomically: true, encoding: .utf8)
        }
    }

    private func exercisePassages(_ second: Bool) async throws {
        func require(_ value: Bool, _ line: Int = #line) throws {
            if !value { throw PassageIndex.Failure.database("assertion line \(line)") }
        }
        func settled(_ expected: Int = 0) async throws {
            let count = await passageTask?.value
            try require(count == expected)
        }
        let database = CollectionPassages.database(root)
        let name = "浮光试读"
        let words = (0..<44).map { "第\($0)段 quiet shore" }.joined(separator: "\n")
        let work = OfflineClassic(title: name, author: "自编", text: words)
        func add() async throws {
            install(work)
            for _ in 0..<300 {
                if !busy && index.volumes.count == 1 { return }
                try await Task.sleep(for: .milliseconds(50))
            }
            throw PassageIndex.Failure.database("add timeout")
        }
        try await settled()
        if !second {
            try require(index.volumes.isEmpty)
            try await add()
            try await settled()
        }
        guard let item = index.volumes.first else { throw PassageIndex.Failure.invalidInput }
        let key = item.storageKey
        let db = try PassageIndex(file: database)
        let hits = try db.find("quiet shore")
        try require(hits.count == 44 && hits.first?.book == key && hits.first?.paragraph == 2)
        try require(hits.first?.revision == "import-1:" + item.id)
        let defaults = UserDefaults.standard
        let mark = key + ".paragraph"
        if second {
            try require(defaults.integer(forKey: mark) == 19 && defaults.string(forKey: key) == "annotation-sentinel")
            try require(archive([item.id]))
            try await settled()
            try require(db.find(name).isEmpty && db.revisions().isEmpty)
            try require(defaults.integer(forKey: mark) == 19 && defaults.string(forKey: key) == "annotation-sentinel")
            return
        }
        try require(defaults.object(forKey: mark) == nil && defaults.object(forKey: key) == nil)
        try require(archive([item.id]))
        try await settled()
        try require(db.find(name).isEmpty)
        // Block after parsing and remove the book while the result is pending.
        let hold = root.appendingPathComponent("hold")
        let paused = root.appendingPathComponent("paused")
        try Data().write(to: hold)
        defer { try? FileManager.default.removeItem(at: hold) }
        try require(recover([item.id]))
        for _ in 0..<200 {
            if FileManager.default.fileExists(atPath: paused.path) { break }
            try await Task.sleep(for: .milliseconds(50))
        }
        try require(FileManager.default.fileExists(atPath: paused.path))
        let old = passageTask
        try require(archive([item.id]))
        try require(old?.isCancelled == true)
        try FileManager.default.removeItem(at: hold)
        try await settled()
        try require(db.find(name).isEmpty && !FileManager.default.fileExists(atPath: root.appendingPathComponent("late-write").path))
        try await add()
        try await settled()
        try require(index.volumes.first?.storageKey == key && db.find("quiet shore") == hits)
        try require(archive([item.id]))
        try await settled()
        try require(recover([item.id]))
        try await settled()
        try require(db.find("quiet shore") == hits)
        defaults.set(19, forKey: mark)
        defaults.set("annotation-sentinel", forKey: key)
        // Simulate a missing file during reconciliation. Return it before restart.
        let parked = root.appendingPathComponent("parked")
        try FileManager.default.moveItem(at: url(item), to: parked)
        passageSources = nil
        syncPassages()
        try await settled(1)
        try require(db.find(name).isEmpty)
        try FileManager.default.moveItem(at: parked, to: url(item))
    }
}
