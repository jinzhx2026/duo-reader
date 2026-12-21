"""Cost probes for disposable #393 builds. Production source is never rewritten in git."""
from pathlib import Path

def instrument(inject):
    def worker(needle, replacement):
        inject("CollectionPassages", needle, replacement)
    def store(needle, replacement):
        inject("CollectionStore", needle, replacement)

    # Reuse the exact #393 generator once. No indexing in the preparation process.
    store("        if !restart {", '        if ProcessInfo.processInfo.arguments.contains("-pairPrepare") {')
    store("            try check(change { $0.volumes = volumes })", """
            try check(change { $0.volumes = volumes })
            return "prepared=169" """)
    store("        precondition(Thread.isMainThread)", """
        precondition(Thread.isMainThread)
        if ProcessInfo.processInfo.arguments.contains("-pairPrepare") { return }""")
    worker('root.appendingPathComponent("PassageCache", isDirectory: true)', """
        let name = ProcessInfo.processInfo.arguments.first(where: { $0.hasPrefix("-pairDB") })!
        return root.appendingPathComponent(name, isDirectory: true)""")

    store("        passageTask = Task.detached(priority: .utility) { [passageWorker, root, next] in", """
        let requested: TaskPriority = ProcessInfo.processInfo.arguments.contains("-pairMedium") ? .medium : .utility
        let submitted = DispatchTime.now().uptimeNanoseconds
        passageTask = Task.detached(priority: requested) { [passageWorker, root, next] in
            let entered = DispatchTime.now().uptimeNanoseconds""")
    store("passageWorker.reconcile(root: root, books: next, force: force)",
          "passageWorker.reconcile(root: root, books: next, force: force, submitted: submitted, entered: entered)")
    worker("force: Bool = false) throws -> Int {", "force: Bool = false, submitted: UInt64, entered: UInt64) throws -> Int {")
    worker("    private(set) var baseline =", '    private(set) var workerReport = ""\n    private(set) var baseline =')
    worker("        defer { baseline.us = (DispatchTime.now().uptimeNanoseconds - started) / 1000 }", r"""
        let priority = Task.currentPriority.rawValue
        var read: UInt64 = 0, digest: UInt64 = 0, parse: UInt64 = 0, write: UInt64 = 0
        var setup: UInt64 = 0
        let faults = ProcessInfo.processInfo.arguments.contains("-pairFaults")
        defer {
            let elapsed = DispatchTime.now().uptimeNanoseconds - started
            baseline.us = elapsed / 1000
            let other = elapsed - setup - read - digest - parse - write
            workerReport = "priority=\(priority),\(Task.currentPriority.rawValue) dispatchUs=\((entered-submitted)/1000) actorUs=\((started-entered)/1000) dbSetupUs=\(setup/1000) readUs=\(read/1000) digestUs=\(digest/1000) parseUs=\(parse/1000) writeUs=\(write/1000) otherUs=\(other/1000)"
            let flag = root.appendingPathComponent("done-\(ProcessInfo.processInfo.processIdentifier)")
            try? Data().write(to: flag, options: .atomic)
        }""")
    worker("        let index = try PassageIndex(file: file)", """
        let opening = DispatchTime.now().uptimeNanoseconds
        let index = try PassageIndex(file: file)""")
    worker("        let revisions = try index.revisions()", """
        let revisions = try index.revisions()
        setup = DispatchTime.now().uptimeNanoseconds - opening""")
    worker("                    let bytes = try Data(contentsOf:", """
                    let reading = DispatchTime.now().uptimeNanoseconds
                    let bytes = try Data(contentsOf:""")
    worker("                    baseline.hashed += 1", """
                    read += DispatchTime.now().uptimeNanoseconds - reading
                    baseline.hashed += 1""")
    worker("                    let id = SHA256", """
                    let hashing = DispatchTime.now().uptimeNanoseconds
                    let id = SHA256""")
    worker("                    guard id == source.digest", """
                    digest += DispatchTime.now().uptimeNanoseconds - hashing
                    guard id == source.digest""")
    worker("                    let paragraphs = try ImportedBook", """
                    let parsing = DispatchTime.now().uptimeNanoseconds
                    let paragraphs = try ImportedBook""")
    worker("                    baseline.rows += paragraphs.count", """
                    parse += DispatchTime.now().uptimeNanoseconds - parsing
                    baseline.rows += paragraphs.count
                    if faults {
                        let hold = root.appendingPathComponent("hold")
                        if fm.fileExists(atPath: hold.path) {
                            try Data().write(to: root.appendingPathComponent("paused"))
                            let until = Date().addingTimeInterval(30)
                            while fm.fileExists(atPath: hold.path) && Date() < until {
                                Thread.sleep(forTimeInterval: 0.02)
                            }
                        }
                    }""")
    replace = "                    try index.replace(book: key, revision: source.revision, paragraphs: paragraphs)"
    worker(replace, """
                    if faults && Task.isCancelled {
                        try Data().write(to: root.appendingPathComponent("late-write"))
                    }
                    let writing = DispatchTime.now().uptimeNanoseconds
""" + replace + """
                    write += DispatchTime.now().uptimeNanoseconds - writing""")
    store("        let errors = await job.value", r"""
        // Don't promote the detached task via await during its measured interval.
        let signal = root.appendingPathComponent("done-\(ProcessInfo.processInfo.processIdentifier)")
        let deadline = Date().addingTimeInterval(210)
        while !FileManager.default.fileExists(atPath: signal.path) {
            try check(Date() < deadline)
            try await Task.sleep(for: .milliseconds(25))
        }
        let errors = await job.value""")
    store('        for word in ["雾灯", "OrbitLanternAcrossTheReef"] {', """
        let report = await passageWorker.workerReport
        log += " " + report
        for word in ["雾灯", "OrbitLanternAcrossTheReef"] {""")
    store("                let hit = matches[0].hit", """
                let lines = try await originalPassage(matches[0])
                try check(lines[117] == matches[0].text)
                let hit = matches[0].hit""")
    store("        try check(dbSize > 0)", """
        try check(dbSize > 0 && stats.bytes == 2757715)
        if ProcessInfo.processInfo.arguments.contains("-pairFaults") {
            try await checkWorkerChanges(target)
            log += " faults=verified"
        }""")
    with Path("DuoReader/CollectionStore.swift").open("a") as out:
        out.write(Path("ci/WorkerChanges.swift").read_text())
