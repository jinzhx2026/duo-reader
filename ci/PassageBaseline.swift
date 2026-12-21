
// Only appended in the disposable CI build. No reader or hall is mounted.
extension CollectionStore {
    func benchmarkPassages() async {
        let restart = ProcessInfo.processInfo.arguments.contains("-verify")
        let result = URL.documentsDirectory.appendingPathComponent(restart ? "verify.txt" : "seed.txt")
        do {
            let metrics = try await measureLibrary(restart)
            try "PASS pid=\(ProcessInfo.processInfo.processIdentifier) verify=\(restart) \(metrics)"
                .write(to: result, atomically: true, encoding: .utf8)
        } catch {
            try? "FAIL \(error)".write(to: result, atomically: true, encoding: .utf8)
        }
    }

    private func measureLibrary(_ restart: Bool) async throws -> String {
        func check(_ ok: Bool, _ line: Int = #line) throws {
            if !ok { throw PassageIndex.Failure.database("baseline line \(line)") }
        }
        let folder = root
        let db = CollectionPassages.database(folder)
        if !restart {
            try check(index.volumes.isEmpty && !FileManager.default.fileExists(atPath: db.path))
            let volumes = try await Task.detached(priority: .utility) {
                try (0..<169).map { n -> OwnedVolume in
                    let body = (0..<128).map { i -> String in
                        let target = (n == 168 && i == 117) ? "雾灯 OrbitLanternAcrossTheReef" : "波光"
                        return "航行手记第\(n)册第\(i)段。\(target)。渡船绕过岛屿，海鸟在码头边低飞。The tide turns near the northern pier."
                    }.joined(separator: "\n")
                    let bytes = Data(body.utf8)
                    let id = SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
                    let name = id + ".txt"
                    try bytes.write(to: folder.appendingPathComponent(name))
                    return OwnedVolume(id: id, title: "航行手记\(n)", author: "自编", file: name,
                                       source: nil, hints: "渡船", group: "inbox", manual: false)
                }
            }.value
            try check(change { $0.volumes = volumes })
        }
        guard let job = passageTask, index.volumes.count == 169,
              let target = index.volumes.first(where: { $0.title == "航行手记168" }) else {
            throw PassageIndex.Failure.invalidInput
        }
        let errors = await job.value
        let stats = await passageWorker.baseline
        try check(errors == 0 && stats.hashed == 169 && !stats.main && stats.rows == (restart ? 0 : 21632))
        var log = "books=169 paragraphs=21632 bytes=\(stats.bytes) hashed=\(stats.hashed) parsedRows=\(stats.rows) workerMain=\(stats.main) reconcileUs=\(stats.us) mainSyncUs=\(baselineSync)"
        for word in ["雾灯", "OrbitLanternAcrossTheReef"] {
            var times = [UInt64]()
            for _ in 0..<5 {
                let start = DispatchTime.now().uptimeNanoseconds
                let (matches, failed) = try await searchPassages(word)
                times.append((DispatchTime.now().uptimeNanoseconds - start) / 1000)
                try check(failed == 0 && matches.count == 1)
                let hit = matches[0].hit
                try check(hit.book == target.storageKey && hit.paragraph == 117)
                let prefix = "航行手记第168册第117段。" + (word == "雾灯" ? "" : "雾灯 ")
                try check(hit.selection == NSRange(location: prefix.utf16.count, length: word.utf16.count))
            }
            log += " \(word)Us=\(times) median=\(times.sorted()[2])"
        }
        let dbSize = try db.resourceValues(forKeys: [.fileSizeKey]).fileSize ?? 0
        try check(dbSize > 0)
        return log + " dbBytes=\(dbSize)"
    }
}
