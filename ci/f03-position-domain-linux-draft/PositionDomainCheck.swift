import Foundation
import SQLite3

@main struct PositionDomainCheck {
    static func require(_ ok: Bool, _ detail: String) throws {
        guard ok else { throw NSError(domain: "F03PositionDomainCheck." + detail, code: 1) }
    }
    static func execute(_ db: OpaquePointer, _ sql: String) throws {
        guard sqlite3_exec(db, sql, nil, nil, nil) == SQLITE_OK else {
            throw NSError(domain: "F03SyntheticSQLiteCommand", code: 2)
        }
    }
    static func mutate(_ url: URL) throws {
        var handle: OpaquePointer?
        guard sqlite3_open_v2(url.path, &handle, SQLITE_OPEN_READWRITE, nil) == SQLITE_OK,
              let db = handle else {
            sqlite3_close(handle); throw NSError(domain: "F03SyntheticSQLiteOpen", code: 3)
        }
        defer { sqlite3_close(db) }
        // Only this exclusively created synthetic derived cache. Keep FTS
        // text and rowid intact, and the persisted correct count unchanged.
        try execute(db, "UPDATE passages SET pos=0.5 WHERE book='owned.bad' AND pos=1")
        try require(sqlite3_changes(db) == 1, "oneMutation")
        try execute(db, "INSERT INTO terms(terms,rank) VALUES('integrity-check',1)")
        var raw: OpaquePointer?
        guard sqlite3_prepare_v2(db, "SELECT pos,typeof(pos),CAST(pos AS INTEGER),body FROM passages WHERE book='owned.bad' AND pos=0.5", -1, &raw, nil) == SQLITE_OK, let stmt = raw
        else { throw NSError(domain: "F03SyntheticSQLiteStatement", code: 4) }
        defer { sqlite3_finalize(stmt) }
        try require(sqlite3_step(stmt) == SQLITE_ROW, "fractionalRow")
        try require(sqlite3_column_double(stmt, 0) == 0.5 && sqlite3_column_type(stmt, 0) == SQLITE_FLOAT &&
                    String(cString: sqlite3_column_text(stmt, 1)) == "real" && sqlite3_column_int64(stmt, 2) == 0 &&
                    String(cString: sqlite3_column_text(stmt, 3)) == "OrbitLantern middle 星图", "actualFractionalAndCast")
        try require(sqlite3_step(stmt) == SQLITE_DONE, "soleFractionalRow")
    }
    static func main() throws {
        let args = CommandLine.arguments
        try require(args.count == 2 && args[1].hasPrefix("/"), "exactFreshRoot")
        let root = URL(fileURLWithPath: args[1], isDirectory: true)
        let fm = FileManager.default
        try require(root.resolvingSymlinksInPath().path == root.path && fm.contentsOfDirectory(atPath: root.path).isEmpty, "emptyOwnedRoot")
        let db = root.appendingPathComponent("index.sqlite")
        let index = try PassageIndex(file: db)
        let good = "owned.good", bad = "owned.bad", rev = "synthetic-revision"
        let goodText = ["OrbitLantern good zero 星图", "OrbitLantern good one 星图", "OrbitLantern good two 星图"]
        let badText = ["OrbitLantern first 星图", "OrbitLantern middle 星图", "OrbitLantern last 星图"]
        _ = try index.replace(book: good, revision: rev, paragraphs: goodText)
        _ = try index.replace(book: bad, revision: rev, paragraphs: badText)
        let initial = try index.snapshots()
        try require(initial.count == 2 && initial[good]?.complete == true && initial[bad]?.complete == true, "actualInitialSnapshots")
        try mutate(db)
        let damaged = try index.snapshots()
        try require(damaged[good]?.complete == true && damaged[bad]?.rows == 3 && damaged[bad]?.hasCount == true, "sameWitness")
        for phrase in ["OrbitLantern", "星图"] {
            let admitted = try index.find(phrase, books: [good])
            try require(admitted.map(\.paragraph) == [0,1,2] && admitted.allSatisfy { $0.book == good }, "healthyIndependentAdmission")
            #if F03_POSITION_GUARD
            try require(damaged[bad]?.contiguous == false && damaged[bad]?.complete == false, "integerDomainReject")
            do {
                _ = try index.find(phrase, books: [bad])
                throw NSError(domain: "F03UnexpectedMalformedPositionAdmission", code: 5)
            } catch PassageIndex.Failure.invalidInput {}
            #else
            try require(damaged[bad]?.contiguous == true && damaged[bad]?.complete == true, "legacyFalseCompleteness")
            let hits = try index.find(phrase, books: [bad])
            try require(hits.map(\.paragraph) == [0,0,2], "legacyIntegerCollapse")
            let text = try index.text(for: hits[1])
            try require(text == badText[0] && text != badText[1], "legacyWrongTextLookup")
            #endif
        }
        // Exact actual index operations, not claimed automatic actor repair.
        try index.remove(book: bad)
        let removed = try index.snapshots()
        try require(removed.count == 1 && removed[bad] == nil && removed[good]?.complete == true, "actualRemoveBothTables")
        _ = try index.replace(book: bad, revision: rev, paragraphs: badText)
        let restored = try index.snapshots()
        try require(restored.count == 2 && restored[bad]?.complete == true && restored[good]?.complete == true, "actualReplaceRecovery")
        for (book, fixture) in [(good, goodText), (bad, badText)] {
            let hits = try index.find("OrbitLantern", books: [book])
            try require(hits.map(\.paragraph) == [0,1,2], "restoredAnchors")
            for hit in hits {
                let value = try index.text(for: hit)
                try require(value == fixture[hit.paragraph], "restoredExactText")
            }
        }
        #if F03_POSITION_GUARD
        print("F03_LINUX_SWIFT_INTEGER_POSITION_GUARD_RECOVERY_OK")
        #else
        print("F03_LINUX_SWIFT_LEGACY_POSITION_COLLAPSE_OBSERVED")
        #endif
    }
}
