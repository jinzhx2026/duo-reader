import Foundation

// Dormant Foundation-only fixture. No store, app, file or network I/O.
// Compile with exact selected ReadingRecord, ReadingWindow, ReaderLayout,
// StrictReadingRecordJSON. Do not link the existing @main fixture runner.
@main
struct BundledFixedPageStrictAdmissionFixtures {
    private enum FixedFailure: Error, Equatable { case bounds, importedRecord, missingNote }

    // Fixture-only candidate contract. Strict JSON admission is lexical and
    // lossless, not semantic page ownership/range validation. The caller must
    // independently establish exact bundled edition/key/pageCount.
    private static func fixed(_ data: Data, count: Int, target: Int) throws -> ReadingRecord {
        let value = try StrictReadingRecordJSON.readingRecord(from: data)
        guard value.paragraphCount == nil else { throw FixedFailure.importedRecord }
        guard count > 0, (0..<count).contains(target),
              (0..<count).contains(value.page),
              value.bookmarks.allSatisfy({ (0..<count).contains($0) }),
              value.seen.allSatisfy({ (0..<count).contains($0) }),
              value.notes.keys.allSatisfy({ (0..<count).contains($0) }),
              (value.extracts ?? []).allSatisfy({ (0..<count).contains($0.index) })
        else { throw FixedFailure.bounds }
        guard value.notes[target] != nil else { throw FixedFailure.missingNote }
        return value
    }

    private static let original = #"{"page":1,"bookmarks":[2,0],"visited":[0,1],"annotations":{"0":{"text":"甲","important":false,"quote":"灯塔 e\u0301","evidenceTerms":["灯塔","e\u0301","灯塔"],"capturedRevision":"legacy"},"2":{"text":"乙","important":true,"quote":"河流 é","subject":"","evidenceTerms":[]}}}"#

    private static func bytes(_ json: String) -> Data { Data(json.utf8) }

    private static func semanticReject(_ raw: String, count: Int = 3, target: Int = 0,
                                       _ expected: FixedFailure) {
        let acceptedByLexicalLayer: ReadingRecord
        do { acceptedByLexicalLayer = try StrictReadingRecordJSON.readingRecord(from: bytes(raw)) }
        catch { preconditionFailure("expected lexical admission, got \(error)") }
        _ = acceptedByLexicalLayer
        do {
            _ = try fixed(bytes(raw), count: count, target: target)
            preconditionFailure("expected fixed-page rejection \(expected)")
        } catch let failure as FixedFailure {
            precondition(failure == expected, "\(failure) != \(expected)")
        } catch { preconditionFailure("unexpected fixed-page error \(error)") }
    }

    private static func lexicalReject(_ raw: String, _ expected: StrictReadingRecordJSON.Failure) {
        do {
            _ = try fixed(bytes(raw), count: 3, target: 0)
            preconditionFailure("expected strict rejection \(expected)")
        } catch let failure as StrictReadingRecordJSON.Failure {
            precondition(failure == expected, "\(failure) != \(expected)")
        } catch { preconditionFailure("unexpected strict error \(error)") }
    }

    static func main() throws {
        let raw = bytes(original)
        let pristine = try fixed(raw, count: 3, target: 0)
        let largest = try fixed(raw, count: 3, target: 2)
        precondition(pristine.paragraphCount == nil && largest.paragraphCount == nil)
        precondition(pristine.page == 1 && pristine.bookmarks == [0,2] && pristine.seen == [0,1])
        let a = pristine.notes[0]!, b = pristine.notes[2]!
        precondition(a.subject == nil && b.subject?.isEmpty == true)
        precondition(a.evidenceTerms?.map { Array($0.utf8) } == [
            Array("灯塔".utf8), Array("e\u{0301}".utf8), Array("灯塔".utf8)])
        precondition(b.evidenceTerms?.isEmpty == true)
        precondition(a.capturedRevision == "legacy" && b.capturedRevision == nil)
        let noTerms = original.replacingOccurrences(of: ",\"evidenceTerms\":[]", with: "")
        let missingTerms = try fixed(bytes(noTerms), count: 3, target: 2)
        precondition(missingTerms.notes[2]?.evidenceTerms == nil && b.evidenceTerms?.isEmpty == true)
        precondition(a.quote.utf8.elementsEqual("灯塔 e\u{0301}".utf8))
        precondition(b.quote.utf8.elementsEqual("河流 \u{00E9}".utf8))
        precondition(!"e\u{0301}".utf8.elementsEqual("\u{00E9}".utf8))

        // Boundary and target checks against canonically valid JSON.
        semanticReject(original, count: 0, .bounds)
        semanticReject(original, target: -1, .bounds)
        semanticReject(original, target: 3, .bounds)
        semanticReject(original, target: 1, .missingNote)
        semanticReject(original.replacingOccurrences(of: "\"page\":1", with: "\"page\":3"), .bounds)
        semanticReject(original.replacingOccurrences(of: "\"page\":1", with: "\"page\":-1"), .bounds)
        semanticReject(original.replacingOccurrences(of: "\"2\":{", with: "\"3\":{"), .bounds)
        semanticReject(original.replacingOccurrences(of: "\"2\":{", with: "\"-1\":{"), .bounds)
        semanticReject(original.replacingOccurrences(of: "[2,0]", with: "[3,0]"), .bounds)
        semanticReject(original.replacingOccurrences(of: "\"visited\":[0,1]", with: "\"visited\":[0,-1]"), .bounds)
        semanticReject(original.replacingOccurrences(of: "\"page\":1", with: "\"page\":1,\"paragraphCount\":3"), .importedRecord)

        // Lexical gate must remain stricter than Codable / private projection.
        lexicalReject(original.replacingOccurrences(of: "\"0\":{", with: "\"00\":{"), .schemaMismatch)
        lexicalReject(original.replacingOccurrences(of: "\"0\":{", with: "\"-0\":{"), .schemaMismatch)
        lexicalReject(original.replacingOccurrences(of: "\"0\":{", with: "\"x\":{"), .schemaMismatch)
        lexicalReject(original.replacingOccurrences(of: "\"2\":{", with: "\"\\u0030\":{"), .duplicateMember)
        lexicalReject(original.replacingOccurrences(of: "\"text\":\"甲\"", with: "\"text\":\"甲\",\"te\\u0078t\":\"甲\""), .duplicateMember)
        lexicalReject(original.replacingOccurrences(of: "\"text\":\"甲\"", with: "\"text\":\"甲\",\"future\":\"保留\""), .lossyRoundTrip)
        let nullSubject = original.replacingOccurrences(of: "\"text\":\"甲\"", with: "\"text\":\"甲\",\"subject\":null")
        lexicalReject(nullSubject, .lossyRoundTrip)
        let displayOnly = try StrictReadingRecordJSON.atlasPrivateProjection(from: bytes(nullSubject))
        precondition(displayOnly.usedLegacyOptionalNulls && displayOnly.notes.count == 2)
        lexicalReject(original.replacingOccurrences(of: "\"page\":1", with: "\"page\":1,\"paragraphCount\":null"), .lossyRoundTrip)

        // Actual selected field-only writer helpers, never annotate/re-capture.
        // Exercise exact encoded/reloaded fields, including nil/empty terms
        // and subject. No UserDefaults call, no persistence assertion.
        var revised = pristine
        precondition(revised.editReaderNotePersonalFields(0, text: "新", important: true))
        precondition(revised.editReaderNotePersonalFields(2, text: "乙", important: false))
        let reencoded = try JSONEncoder().encode(revised)
        let fresh = try fixed(reencoded, count: 3, target: 0)
        let newA = fresh.notes[0]!, newB = fresh.notes[2]!
        precondition(newA.text == "新" && newA.important && newB.text == "乙" && !newB.important)
        precondition(newA.quote.utf8.elementsEqual(a.quote.utf8) && newB.quote.utf8.elementsEqual(b.quote.utf8))
        precondition(newA.evidenceTerms?.map { Array($0.utf8) } == a.evidenceTerms?.map { Array($0.utf8) })
        precondition(newB.evidenceTerms?.isEmpty == true && newA.subject == nil && newB.subject?.isEmpty == true)
        precondition(newA.capturedRevision == a.capturedRevision && newB.capturedRevision == b.capturedRevision)
        precondition(fresh.page == pristine.page && fresh.bookmarks == pristine.bookmarks && fresh.seen == pristine.seen)
        var removed = fresh
        precondition(removed.deleteReaderNoteOnly(0))
        let afterDelete = try fixed(JSONEncoder().encode(removed), count: 3, target: 2)
        precondition(afterDelete.notes[0] == nil && afterDelete.notes.count == 1)
        precondition(afterDelete.notes[2]?.quote.utf8.elementsEqual(b.quote.utf8) == true)
        precondition(afterDelete.notes[2]?.evidenceTerms?.isEmpty == true && afterDelete.notes[2]?.subject?.isEmpty == true)
        precondition(afterDelete.page == pristine.page && afterDelete.bookmarks == pristine.bookmarks && afterDelete.seen == pristine.seen)
        print("E02_FIXED_PAGE_STRICT_ADMISSION_SOURCE_FIXTURE_OK")
    }
}
