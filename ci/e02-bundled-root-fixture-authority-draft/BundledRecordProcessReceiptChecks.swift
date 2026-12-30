import Foundation

// Two sequential invocations in one private, ephemeral HOME and one random
// fixture suite. Graceful process-to-process observation, not crash durability.
@main
struct BundledRecordProcessReceiptChecks {
    typealias W = BundledRecordFixtureAuthority

    static func requirePrivateHome(_ home: String) {
        let env = ProcessInfo.processInfo.environment
        let path = URL(fileURLWithPath: home).standardizedFileURL
        precondition(home.hasPrefix("/tmp/") && path.path == home &&
                     path.resolvingSymlinksInPath().path == home &&
                     env["HOME"] == home && env["CFFIXED_USER_HOME"] == home &&
                     env["XDG_CONFIG_HOME"] == home + "/.config" &&
                     NSHomeDirectory() == home)
        let attrs = try! FileManager.default.attributesOfItem(atPath: home)
        precondition((attrs[.type] as? FileAttributeType) == .typeDirectory &&
                     ((attrs[.posixPermissions] as? NSNumber)?.intValue ?? 0) == 0o700)
    }

    static func requireSuite(_ suite: String) {
        let head = "duo.isolated.bundled-authority."
        precondition(suite.hasPrefix(head))
        let tail = String(suite.dropFirst(head.count))
        guard let id = UUID(uuidString: tail) else { preconditionFailure("suite id") }
        precondition(id.uuidString == tail)
    }

    @MainActor
    static func main() throws {
        let args = CommandLine.arguments
        precondition(args.count == 4 || args.count == 5)
        let mode = args[1], suite = args[2], home = args[3]
        requirePrivateHome(home)
        requireSuite(suite)
        let pid = ProcessInfo.processInfo.processIdentifier
        let key = "reader.sample.mist"
        let prefix = #" { "bookmarks":[2,0], "annotations":{"1":{"text":"new \"page\":0","important":true,"quote":"e\u0301","evidenceTerms":[]}}, "pa\u0067e" : "#
        let ending = #" , "flowPosition":"AQI=", "flowPoints":24, "continuous":false "#
        let tail = "} "
        let initial = Data((prefix + "0" + ending + tail).utf8)
        let expected = Data((prefix + "1" + ending + #","visited":[0,1]"# + tail).utf8)
        guard let witness = UserDefaults(suiteName: suite) else { preconditionFailure("isolated suite") }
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
            precondition(args.count == 5)
            guard let writerPID = Int32(args[4]), writerPID > 0, writerPID != pid
            else { preconditionFailure("distinct process") }
            guard let actual = raw() else { preconditionFailure("reader has no record") }
            precondition(actual == expected)
            let admitted = try StrictReadingRecordJSON.readingRecord(from: actual)
            precondition(admitted.page == 1 && admitted.seen == [0,1] &&
                         admitted.bookmarks == [0,2] && admitted.continuous == false &&
                         admitted.flowPoints == 24 && admitted.flowPosition == Data([1,2]))
            precondition(admitted.notes[1]?.text == "new \"page\":0" &&
                         admitted.notes[1]?.quote.utf8.elementsEqual("e\u{0301}".utf8) == true &&
                         admitted.notes[1]?.evidenceTerms?.isEmpty == true)
            precondition(raw() == actual)
            print("E02_BUNDLED_PROCESS_READER_OK pid=\(pid)")
        } else {
            preconditionFailure("mode")
        }
    }
}
