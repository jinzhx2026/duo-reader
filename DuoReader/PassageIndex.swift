import Foundation
import SQLite3

/// Derived data only. Call from one serial worker per library. No reading-history writes.
final class PassageIndex {
    struct Hit: Equatable {
        let book: String
        let revision: String
        let paragraph: Int
        let selection: NSRange   // UTF-16 within ImportedBook.paragraphs[paragraph]
    }
    enum Failure: Error { case invalidInput, database(String) }
    private var db: OpaquePointer!

    init(file: URL) throws {
        var connection: OpaquePointer?
        guard sqlite3_open(file.path, &connection) == SQLITE_OK, let handle = connection else {
            sqlite3_close(connection)
            throw Failure.database("open")
        }
        db = handle
        do {
            try execute("PRAGMA secure_delete=ON")
            try execute("CREATE TABLE IF NOT EXISTS passages(book TEXT NOT NULL, rev TEXT NOT NULL, pos INTEGER NOT NULL, body TEXT NOT NULL, UNIQUE(book,pos))")
            try execute("CREATE VIRTUAL TABLE IF NOT EXISTS terms USING fts5(body,content='passages',content_rowid='rowid',tokenize='trigram')")
            try execute("CREATE TRIGGER IF NOT EXISTS insert_term AFTER INSERT ON passages BEGIN INSERT INTO terms(rowid,body) VALUES(new.rowid,new.body); END")
            try execute("CREATE TRIGGER IF NOT EXISTS delete_term AFTER DELETE ON passages BEGIN INSERT INTO terms(terms,rowid,body) VALUES('delete',old.rowid,old.body); END")
            try execute("CREATE TRIGGER IF NOT EXISTS change_term AFTER UPDATE OF body ON passages WHEN old.body<>new.body BEGIN INSERT INTO terms(terms,rowid,body) VALUES('delete',old.rowid,old.body); INSERT INTO terms(rowid,body) VALUES(new.rowid,new.body); END")
        } catch {
            sqlite3_close(handle)
            db = nil
            throw error
        }
    }
    deinit { sqlite3_close(db) }

    private func check(_ code: Int32) throws {
        guard code == SQLITE_OK else { throw Failure.database(String(cString: sqlite3_errmsg(db))) }
    }
    private func statement<T>(_ sql: String, _ work: (OpaquePointer) throws -> T) throws -> T {
        var raw: OpaquePointer?
        try check(sqlite3_prepare_v2(db, sql, -1, &raw, nil))
        guard let stmt = raw else { throw Failure.database("prepare") }
        defer { sqlite3_finalize(stmt) }
        return try work(stmt)
    }
    private func bind(_ stmt: OpaquePointer, _ values: [String]) throws {
        try check(sqlite3_reset(stmt))
        for (i, text) in values.enumerated() {
            guard !text.utf8.contains(0) else { throw Failure.invalidInput }
            try check(sqlite3_bind_text(stmt, Int32(i + 1), text, -1, unsafeBitCast(-1, to: sqlite3_destructor_type.self)))
        }
    }
    private func execute(_ sql: String, _ values: [String] = []) throws {
        try statement(sql) { stmt in
            try bind(stmt, values)
            while true {
                let code = sqlite3_step(stmt)
                if code == SQLITE_DONE { return }
                if code != SQLITE_ROW { throw Failure.database(String(cString: sqlite3_errmsg(db))) }
            }
        }
    }

    func revisions() throws -> [String: String] {
        try statement("SELECT book,rev FROM passages GROUP BY book,rev") { stmt in
            var result = [String: String]()
            while true {
                let code = sqlite3_step(stmt)
                if code == SQLITE_DONE { return result }
                guard code == SQLITE_ROW else { throw Failure.database(String(cString: sqlite3_errmsg(db))) }
                result[String(cString: sqlite3_column_text(stmt, 0))] = String(cString: sqlite3_column_text(stmt, 1))
            }
        }
    }

    /// Complete ordered snapshot. Revision includes the parser version. A changed
    /// revision invalidates old anchors, even for paragraphs whose text is unchanged.
    @discardableResult
    func replace(book: String, revision: String, paragraphs: [String]) throws -> Int {
        guard !book.isEmpty, !revision.isEmpty, !paragraphs.isEmpty else { throw Failure.invalidInput }
        try execute("BEGIN IMMEDIATE")
        do {
            try execute("DELETE FROM passages WHERE book=? AND pos>=?", [book, String(paragraphs.count)])
            var writes = Int(sqlite3_changes(db))
            try statement("""
                INSERT INTO passages(book,rev,pos,body) VALUES(?,?,?,?)
                ON CONFLICT(book,pos) DO UPDATE SET rev=excluded.rev,body=excluded.body
                WHERE rev<>excluded.rev OR body<>excluded.body
                """) { stmt in
                for (i, paragraph) in paragraphs.enumerated() {
                    try Task.checkCancellation()
                    try bind(stmt, [book, revision, String(i), paragraph])
                    guard sqlite3_step(stmt) == SQLITE_DONE else { throw Failure.database(String(cString: sqlite3_errmsg(db))) }
                    writes += Int(sqlite3_changes(db))
                }
            }
            try Task.checkCancellation()
            try execute("COMMIT")
            return writes
        } catch {
            try? execute("ROLLBACK")
            throw error
        }
    }

    func remove(book: String) throws {
        try execute("DELETE FROM passages WHERE book=?", [book])
    }

    func text(for hit: Hit) throws -> String {
        try statement("SELECT body FROM passages WHERE book=? AND rev=? AND pos=?") { stmt in
            try bind(stmt, [hit.book, hit.revision, String(hit.paragraph)])
            guard sqlite3_step(stmt) == SQLITE_ROW else { throw Failure.invalidInput }
            return String(cString: sqlite3_column_text(stmt, 0))
        }
    }

    /// One literal match per paragraph. Short Chinese words need the exact scan
    /// because FTS5 trigrams cannot represent fewer than three Unicode scalars.
    func find(_ phrase: String, limit: Int = 100) throws -> [Hit] {
        guard limit > 0, !phrase.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return [] }
        var sql = "SELECT book,rev,pos,body FROM passages"
        var args: [String] = []
        let short = phrase.unicodeScalars.count < 3
        let prefilter = short && !phrase.utf8.contains(0)
        if prefilter {
            // Reject non-candidates without decoding every paragraph into NSString.
            // Keep the literal check below for the exact UTF-16 selection.
            sql += " WHERE instr(CAST(body AS BLOB), CAST(? AS BLOB)) > 0"
            args.append(phrase)
        } else if !short {
            sql += " WHERE rowid IN (SELECT rowid FROM terms WHERE terms MATCH ?)"
            args.append("\"" + phrase.replacingOccurrences(of: "\"", with: "\"\"") + "\"")
        }
        // A single step can now traverse the whole table on a miss.
        if prefilter {
            sqlite3_progress_handler(db, 1000, { _ in Task.isCancelled ? 1 : 0 }, nil)
        }
        defer { if prefilter { sqlite3_progress_handler(db, 0, nil, nil) } }
        sql += " ORDER BY book,pos"
        return try statement(sql) { stmt in
            try bind(stmt, args)
            var results: [Hit] = []
            while results.count < limit {
                try Task.checkCancellation()
                let code = sqlite3_step(stmt)
                if code == SQLITE_INTERRUPT { try Task.checkCancellation() }
                if code == SQLITE_DONE { break }
                guard code == SQLITE_ROW else { throw Failure.database(String(cString: sqlite3_errmsg(db))) }
                let body = String(cString: sqlite3_column_text(stmt, 3)) as NSString
                let range = body.range(of: phrase, options: .literal)
                if range.location != NSNotFound {
                    results.append(Hit(book: String(cString: sqlite3_column_text(stmt, 0)),
                                       revision: String(cString: sqlite3_column_text(stmt, 1)),
                                       paragraph: Int(sqlite3_column_int64(stmt, 2)), selection: range))
                }
            }
            return results
        }
    }
}
