import Foundation

// Two sequential invocations in one private, ephemeral HOME and one random
// fixture suite. Graceful process-to-process observation, not crash durability.
@main
struct BundledRecordProcessDiagnosticChecks {
    typealias W = BundledRecordFixtureAuthority

    // Fixed allowlisted codes only, no raw data, path, key, suite or error.
    // FileHandle writes immediately so a later assertion cannot hide a code.
    static func marker(_ code: String, _ outcome: String) {
        FileHandle.standardOutput.write(Data(("E02_BUNDLED_PROCESS_DIAG " + code + " " + outcome + "\n").utf8))
    }
    static func fail(_ code: String) -> Never {
        marker(code, "FAIL")
        preconditionFailure("bounded fixture diagnostic")
    }
    static func check(_ condition: Bool, _ code: String, report: Bool) {
        guard condition else { fail(code) }
        if report { marker(code, "PASS") }
    }

    static func requirePrivateHome(_ home: String, report: Bool) {
        let env = ProcessInfo.processInfo.environment
        let path = URL(fileURLWithPath: home).standardizedFileURL
        check(home.hasPrefix("/tmp/") && path.path == home &&
              path.resolvingSymlinksInPath().path == home, "HOME_PATH", report: report)
        check(env["HOME"] == home && env["CFFIXED_USER_HOME"] == home &&
              env["XDG_CONFIG_HOME"] == home + "/.config", "HOME_ENV", report: report)
        check(NSHomeDirectory() == home, "HOME_FOUNDATION", report: report)
        guard let attrs = try? FileManager.default.attributesOfItem(atPath: home)
        else { fail("HOME_ATTRIBUTES") }
        check((attrs[.type] as? FileAttributeType) == .typeDirectory &&
              ((attrs[.posixPermissions] as? NSNumber)?.intValue ?? 0) == 0o700,
              "HOME_ATTRIBUTES", report: report)
    }

    static func requireSuite(_ suite: String, report: Bool) {
        let head = "duo.isolated.bundled-authority."
        guard suite.hasPrefix(head) else { fail("SUITE_ID") }
        let tail = String(suite.dropFirst(head.count))
        guard let id = UUID(uuidString: tail) else { fail("SUITE_ID") }
        check(id.uuidString == tail, "SUITE_ID", report: report)
    }

    @MainActor
    static func main() throws {
        let args = CommandLine.arguments
        let report = args.count > 1 && args[1] == "reader"
        check(args.count == 4 || args.count == 5, "ARGS", report: report)
        let mode = args[1], suite = args[2], home = args[3]
        requirePrivateHome(home, report: report)
        requireSuite(suite, report: report)
        let pid = ProcessInfo.processInfo.processIdentifier
        let key = "reader.sample.mist"
        let prefix = #" { "bookmarks":[2,0], "annotations":{"1":{"text":"new \"page\":0","important":true,"quote":"e\u0301","evidenceTerms":[]}}, "pa\u0067e" : "#
        let ending = #" , "flowPosition":"AQI=", "flowPoints":24, "continuous":false "#
        let tail = "} "
        let initial = Data((prefix + "0" + ending + tail).utf8)
        let expected = Data((prefix + "1" + ending + #","visited":[0,1]"# + tail).utf8)
        guard let witness = UserDefaults(suiteName: suite) else { fail("SUITE_OPEN") }
        if report { marker("SUITE_OPEN", "PASS") }
        func raw() -> Data? { witness.persistentDomain(forName: suite)?[key] as? Data }

        if mode == "writer" {
            precondition(args.count == 4)
            // A fresh random domain is mandatory; don't replace any old data.
            precondition(witness.persistentDomain(forName: suite)?.isEmpty != false)
            witness.set(initial, forKey: key)
            precondition(raw() == initial)
            guard let authority = W(fixtureSuiteName: suite) else { preconditionFailure("fixture writer") }
            let book = BundledLibrarySourceAdmission.Edition(key: key, editionID: UUID(),
                title: "雾港来信", author: "林晚舟", text: .harbor, isOwned: false, isPreparedImport: false)
            guard case .success(let opening) = authority.acquire(book, owner: UUID(), route: .reader),
                  case .committed(let moved) = authority.selectFixedPage(opening.lease,
                    expected: opening.snapshot.version, target: 1),
                  case .success(let window) = authority.designateWindow(opening.lease,
                    expected: moved.version, anchor: 1, spread: true),
                  case .committed(let visited) = authority.visitFixed(opening.lease,
                    expected: moved.version, ticket: window)
            else { preconditionFailure("typed writer outcome") }
            precondition(visited.record.page == 1 && visited.record.seen == [0,1] && raw() == expected)
            authority.retire(opening.lease)
            // No synchronize, sleeps, forced flush, overwrite or retry.
            print("E02_BUNDLED_PROCESS_WRITER_OK pid=\(pid)")
        } else if mode == "reader" {
            check(args.count == 5, "READER_ARGS", report: true)
            guard let writerPID = Int32(args[4]), writerPID > 0, writerPID != pid
            else { fail("DISTINCT_PID") }
            marker("DISTINCT_PID", "PASS")
            guard let domain = witness.persistentDomain(forName: suite) else { fail("DOMAIN_PRESENT") }
            marker("DOMAIN_PRESENT", "PASS")
            guard let stored = domain[key] else { fail("KEY_PRESENT") }
            marker("KEY_PRESENT", "PASS")
            guard let actual = stored as? Data else { fail("DATA_TYPE") }
            marker("DATA_TYPE", "PASS")
            check(actual == expected, "EXACT_BYTES", report: true)
            guard let admitted = try? StrictReadingRecordJSON.readingRecord(from: actual)
            else { fail("STRICT_RECORD") }
            marker("STRICT_RECORD", "PASS")
            check(admitted.page == 1 && admitted.seen == [0,1] &&
                  admitted.bookmarks == [0,2] && admitted.continuous == false &&
                  admitted.flowPoints == 24 && admitted.flowPosition == Data([1,2]),
                  "PROGRESS_SEMANTICS", report: true)
            check(admitted.notes[1]?.text == "new \"page\":0" &&
                  admitted.notes[1]?.quote.utf8.elementsEqual("e\u{0301}".utf8) == true &&
                  admitted.notes[1]?.evidenceTerms?.isEmpty == true,
                  "NOTE_SEMANTICS", report: true)
            check(raw() == actual, "FINAL_READBACK", report: true)
            print("E02_BUNDLED_PROCESS_READER_OK pid=\(pid)")
        } else {
            preconditionFailure("mode")
        }
    }
}
