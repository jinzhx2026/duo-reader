
// Temporary simulator fixtures only. Never open a user's database.
extension PassageIndex {
    static func checkCompatibility() throws {
        func require(_ ok: Bool, _ line: Int = #line) throws {
            if !ok { throw Failure.database("compat line \(line)") }
        }
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: dir) }
        let legacy = dir.appendingPathComponent("prior.sqlite")
        do {
            let index = try PassageIndex(file: legacy)
            try index.replace(book: "b", revision: "v1", paragraphs: ["OldHarbor", "雾灯"])
            try index.execute("DROP TRIGGER change_term")
            try index.execute("PRAGMA user_version=7")
        }
        do {
            let index = try PassageIndex(file: legacy)
            try require(try index.revisions() == ["b": "v1"])
            try require(try index.find("OldHarbor").count == 1)
            try index.statement("PRAGMA user_version") { stmt in
                try require(sqlite3_step(stmt) == SQLITE_ROW && sqlite3_column_int(stmt, 0) == 7)
            }
            try index.statement("PRAGMA secure_delete") { stmt in
                try require(sqlite3_step(stmt) == SQLITE_ROW && sqlite3_column_int(stmt, 0) == 1)
            }
            try index.replace(book: "b", revision: "v2", paragraphs: ["NewHarbor", "雾灯"])
            try require(try index.find("OldHarbor").isEmpty)
            try require(try index.find("NewHarbor").first?.revision == "v2")
            try require(try index.find("雾灯").first?.revision == "v2")
            try index.execute("UPDATE passages SET rev='v1' WHERE pos=1")
            var expected = [String: String]()
            try index.statement("SELECT book,rev FROM passages GROUP BY book,rev") { stmt in
                while sqlite3_step(stmt) == SQLITE_ROW {
                    expected[String(cString: sqlite3_column_text(stmt, 0))] = String(cString: sqlite3_column_text(stmt, 1))
                }
            }
            try require(try index.revisions() == expected && expected.count == 1)
            try index.remove(book: "b")
            try require(try index.revisions().isEmpty)
        }
        let invalid = dir.appendingPathComponent("invalid.sqlite")
        let garbage = Data(repeating: 0x7a, count: 4096)
        try garbage.write(to: invalid)
        var rejected = false
        do { _ = try PassageIndex(file: invalid).revisions() } catch { rejected = true }
        try require(rejected)
        try require(try Data(contentsOf: invalid) == garbage)
        let incomplete = dir.appendingPathComponent("incomplete.sqlite")
        do {
            let index = try PassageIndex(file: incomplete)
            try index.execute("DROP TABLE passages")
            try index.execute("CREATE TABLE passages(book TEXT, pos INTEGER, body TEXT)")
            try index.execute("INSERT INTO passages VALUES('b', 0, 'fixture')")
        }
        rejected = false
        do { _ = try PassageIndex(file: incomplete).revisions() } catch { rejected = true }
        try require(rejected)
        var raw: OpaquePointer?
        defer { sqlite3_close(raw) }
        try require(sqlite3_open_v2(incomplete.path, &raw, SQLITE_OPEN_READONLY, nil) == SQLITE_OK)
        var stmt: OpaquePointer?
        defer { sqlite3_finalize(stmt) }
        try require(sqlite3_prepare_v2(raw, "SELECT body FROM passages", -1, &stmt, nil) == SQLITE_OK)
        try require(sqlite3_step(stmt) == SQLITE_ROW && String(cString: sqlite3_column_text(stmt, 0)) == "fixture")
    }
}
