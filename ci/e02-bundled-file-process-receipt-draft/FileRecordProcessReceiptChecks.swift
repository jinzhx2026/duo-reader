import Foundation

// File-backed fixture independent of UserDefaults. Two actual sequential
// processes; seed and updates only in newly created private test directory.
@main
struct FileRecordProcessReceiptChecks {
    static func fail(_ code: String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_FILE_PROCESS_FAILURE code=" + code + "\n").utf8))
        preconditionFailure("bounded file fixture")
    }

    static func run() throws {
        let args = CommandLine.arguments
        guard args.count == 3 || args.count == 4 else { fail("args") }
        let mode = args[1], path = args[2]
        guard (mode == "writer" && args.count == 3) || (mode == "reader" && args.count == 4)
        else { fail("mode") }
        let pid = ProcessInfo.processInfo.processIdentifier
        let store = try IsolatedRecordFile(path: path)
        let prefix = #" { "bookmarks":[2,0], "annotations":{"1":{"text":"new \"page\":0","important":true,"quote":"e\u0301","evidenceTerms":[]}}, "pa\u0067e" : "#
        let ending = #" , "flowPosition":"AQI=", "flowPoints":24, "continuous":false "#
        let tail = "} "
        let initial = Data((prefix + "0" + ending + tail).utf8)
        let expectedPage = Data((prefix + "1" + ending + tail).utf8)
        let expected = Data((prefix + "1" + ending + #","visited":[0,1]"# + tail).utf8)
        let count = LibraryText.harbor.pages.count

        if mode == "writer" {
            let seeded = try store.seedFixture(initial)
            guard seeded.raw == initial else { fail("seedBytes") }
            // Repeated fixture initialization cannot overwrite current data.
            do {
                _ = try store.seedFixture(initial)
                fail("seedOverwrite")
            } catch IsolatedRecordFile.Fault.createFailed { }
            guard try store.readCurrent() == seeded else { fail("seedRetained") }

            let proposal = try StrictReadingRecordJSON.proposeFixedPageToken(
                in: seeded.raw, count: count, expected: 0, target: 1)
            guard case .replacement(let pageBytes) = proposal, pageBytes == expectedPage
            else { fail("pageProposal") }
            let page = try store.publish(expected: seeded, replacement: pageBytes)
            guard page.raw == expectedPage else { fail("pageReadback") }

            // An obsolete image can never deliberately replace a newer one.
            do {
                _ = try store.publish(expected: seeded, replacement: pageBytes)
                fail("staleOverwrite")
            } catch IsolatedRecordFile.Fault.changed { }
            guard try store.readCurrent() == page else { fail("pageRetained") }

            let visit = try StrictReadingRecordJSON.proposeFixedVisitedAppend(
                in: page.raw, count: count, expected: 1, spread: true, allowMissingVisited: true)
            guard case .replacement(let visitBytes) = visit, visitBytes == expected
            else { fail("visitProposal") }
            let settled = try store.publish(expected: page, replacement: visitBytes)
            guard settled.raw == expected, try store.readCurrent() == settled
            else { fail("writerReadback") }
            let record = try StrictReadingRecordJSON.readingRecord(from: settled.raw)
            guard record.page == 1, record.seen == [0,1] else { fail("writerSemantics") }
            // Both replacements returned only after temporary-file fsync,
            // atomic rename, directory fsync and exact readback succeeded.
            print("E02_FILE_PROCESS_WRITER_OK pid=\(pid) fileSync=2 dirSync=2 rename=2")
        } else {
            guard let writerPID = Int32(args[3]), writerPID > 0, writerPID != pid
            else { fail("distinctPID") }
            let actual = try store.readCurrent()
            guard actual.raw == expected else { fail("readerBytes") }
            let admitted = try StrictReadingRecordJSON.readingRecord(from: actual.raw)
            guard admitted.page == 1, admitted.seen == [0,1],
                  admitted.bookmarks == [0,2], admitted.continuous == false,
                  admitted.flowPoints == 24, admitted.flowPosition == Data([1,2]),
                  admitted.notes[1]?.text == "new \"page\":0",
                  admitted.notes[1]?.quote.utf8.elementsEqual("e\u{0301}".utf8) == true,
                  admitted.notes[1]?.evidenceTerms?.isEmpty == true
            else { fail("readerSemantics") }
            guard try store.readCurrent() == actual else { fail("readerReadback") }
            print("E02_FILE_PROCESS_READER_OK pid=\(pid)")
        }
    }

    static func main() {
        do { try run() }
        catch let fault as IsolatedRecordFile.Fault { fail(fault.rawValue) }
        catch { fail("strictRecord") }
    }
}
