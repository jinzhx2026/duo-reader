
// Appended only to the temporary CI target. Runs after all timed process pairs.
extension CollectionStore {
    private func checkWorkerChanges(_ item: OwnedVolume) async throws {
        func require(_ value: Bool, _ line: Int = #line) throws {
            if !value { throw PassageIndex.Failure.database("worker check \(line)") }
        }
        func settled() async throws {
            guard let job = passageTask else { throw PassageIndex.Failure.invalidInput }
            let errors = await job.value
            try require(errors == 0 && !job.isCancelled)
        }
        let file = url(item)
        let original = try Data(contentsOf: file)
        let (before, initialErrors) = try await searchPassages("雾灯")
        try require(before.count == 1 && initialErrors == 0)
        var altered = original
        altered[altered.count - 1] ^= 1
        try altered.write(to: file, options: .atomic)
        var rejected = false
        do { _ = try await originalPassage(before[0]) } catch { rejected = true }
        try require(rejected)
        let stale = try await searchPassages("雾灯")
        try require(stale.0.isEmpty && stale.1 == 1)
        retryPassages()
        guard let mismatch = passageTask else { throw PassageIndex.Failure.invalidInput }
        let errors = await mismatch.value
        try require(errors == 1)
        let missing = try await searchPassages("OrbitLanternAcrossTheReef")
        try require(missing.0.isEmpty && missing.1 == 1)
        try original.write(to: file, options: .atomic)
        retryPassages()
        try await settled()
        let fixed = try await searchPassages("雾灯")
        try require(fixed.0.map(\.hit) == before.map(\.hit) && fixed.1 == 0)

        let fm = FileManager.default
        let hold = root.appendingPathComponent("hold")
        let paused = root.appendingPathComponent("paused")
        let late = root.appendingPathComponent("late-write")
        try require(!fm.fileExists(atPath: paused.path) && !fm.fileExists(atPath: late.path))
        try require(archive([item.id]))
        try await settled()
        let absent = try await searchPassages("雾灯")
        try require(absent.0.isEmpty && absent.1 == 0)
        rejected = false
        do { _ = try await originalPassage(before[0]) } catch { rejected = true }
        try require(rejected)
        try Data().write(to: hold)
        defer { try? fm.removeItem(at: hold); try? fm.removeItem(at: paused) }
        try require(recover([item.id]))
        let until = Date().addingTimeInterval(20)
        while !fm.fileExists(atPath: paused.path) {
            try require(Date() < until)
            try await Task.sleep(for: .milliseconds(25))
        }
        let old = passageTask
        try require(archive([item.id]))
        try require(old?.isCancelled == true)
        try fm.removeItem(at: hold)
        try await settled()
        let db = try PassageIndex(file: CollectionPassages.database(root))
        try require(try db.find("雾灯").isEmpty && !fm.fileExists(atPath: late.path))
        try require(recover([item.id]))
        try await settled()
        let restored = try await searchPassages("雾灯")
        try require(restored.0.map(\.hit) == before.map(\.hit) && restored.1 == 0)
        let lines = try await originalPassage(restored.0[0])
        try require(lines[117] == before[0].text)
    }
}
