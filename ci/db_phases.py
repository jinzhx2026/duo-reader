"""Add after worker_instrument in the isolated disposable target."""
from pathlib import Path

def instrument(inject):
    def db(needle, replacement):
        inject("PassageIndex", needle, replacement)
    def worker(needle, replacement):
        inject("CollectionPassages", needle, replacement)

    db("    private var db: OpaquePointer!", r"""
    private var db: OpaquePointer!
    private var opened: UInt64 = 0, pragma: UInt64 = 0, schema: UInt64 = 0
    private var prepared: UInt64 = 0, first: UInt64 = 0, walk: UInt64 = 0
    private var begin: UInt64 = 0, trim: UInt64 = 0, rows: UInt64 = 0, commit: UInt64 = 0
    private var plan = ""
    private let distinct = ProcessInfo.processInfo.arguments.contains("-dbDistinct")
    var measurement: String {
        "openUs=\(opened/1000) pragmaUs=\(pragma/1000) schemaUs=\(schema/1000) prepareUs=\(prepared/1000) firstUs=\(first/1000) walkUs=\(walk/1000) beginUs=\(begin/1000) trimUs=\(trim/1000) upsertUs=\(rows/1000) commitUs=\(commit/1000) \(plan)"
    }""")
    db("        var connection: OpaquePointer?", """
        let start = DispatchTime.now().uptimeNanoseconds
        var connection: OpaquePointer?""")
    db("        db = handle", """
        db = handle
        let connected = DispatchTime.now().uptimeNanoseconds
        opened = connected - start""")
    db('            try execute("PRAGMA secure_delete=ON")', """
            try execute("PRAGMA secure_delete=ON")
            let configured = DispatchTime.now().uptimeNanoseconds
            pragma = configured - connected""")
    db("        } catch {\n            sqlite3_close(handle)", """
            schema = DispatchTime.now().uptimeNanoseconds - configured
        } catch {
            sqlite3_close(handle)""")
    db('        try statement("SELECT book,rev FROM passages GROUP BY book,rev") { stmt in', r"""
        let start = DispatchTime.now().uptimeNanoseconds
        let sql = distinct
            ? "SELECT book,rev FROM (SELECT DISTINCT book,rev FROM passages) ORDER BY book,rev"
            : "SELECT book,rev FROM passages GROUP BY book,rev"
        return try statement(sql) { stmt in
            let ready = DispatchTime.now().uptimeNanoseconds
            prepared = ready - start
            var firstEnd: UInt64 = 0
            var count = 0
            defer {
                let finish = DispatchTime.now().uptimeNanoseconds
                if firstEnd != 0 {
                    first = firstEnd - ready
                    walk = finish - firstEnd
                }
                let full = sqlite3_stmt_status(stmt, SQLITE_STMTSTATUS_FULLSCAN_STEP, 0)
                let sorts = sqlite3_stmt_status(stmt, SQLITE_STMTSTATUS_SORT, 0)
                let vm = sqlite3_stmt_status(stmt, SQLITE_STMTSTATUS_VM_STEP, 0)
                plan = "distinct=\(distinct) versions=\(count) full=\(full) sorts=\(sorts) vm=\(vm)"
            }""")
    db("                if code == SQLITE_DONE { return result }", """
                if firstEnd == 0 { firstEnd = DispatchTime.now().uptimeNanoseconds }
                if code == SQLITE_DONE { return result }
                count += 1""")
    db('        try execute("BEGIN IMMEDIATE")', """
        let start = DispatchTime.now().uptimeNanoseconds
        try execute("BEGIN IMMEDIATE")
        let locked = DispatchTime.now().uptimeNanoseconds
        begin += locked - start""")
    db("            var writes = Int(sqlite3_changes(db))", """
            var writes = Int(sqlite3_changes(db))
            let trimmed = DispatchTime.now().uptimeNanoseconds
            trim += trimmed - locked""")
    db('            try execute("COMMIT")', """
            let written = DispatchTime.now().uptimeNanoseconds
            rows += written - trimmed
            try execute("COMMIT")
            commit += DispatchTime.now().uptimeNanoseconds - written""")

    worker("        var setup: UInt64 = 0", """
        var setup: UInt64 = 0
        var detail = ""
        var verify: UInt64 = 0""")
    worker("            let flag = root.appendingPathComponent", r"""
            workerReport += " verifyUs=\(verify/1000) " + detail
            let flag = root.appendingPathComponent""")
    worker("        for (key, source) in books {", """
        let checking = DispatchTime.now().uptimeNanoseconds
        for (key, source) in books {""")
    worker("        return failures", """
        verify = DispatchTime.now().uptimeNanoseconds - checking
        detail = index.measurement
        return failures""")
    with Path("DuoReader/PassageIndex.swift").open("a") as out:
        out.write(Path("ci/DBSafety.swift").read_text())
    inject("CollectionStore", '            log += " faults=verified"', """
            try await Task.detached(priority: .utility) { try PassageIndex.checkCompatibility() }.value
            log += " faults=verified compatibility=verified" """)
