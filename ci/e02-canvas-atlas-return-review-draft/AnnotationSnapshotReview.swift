import Foundation

/// Keep the reader’s own words separate from the exact source sentence.
/// The subject is the selected star, not every term elsewhere on the page.
struct ReadingAnnotation: Codable, Equatable {
    var text: String
    let important: Bool
    let quote: String
    let subject: String?
    // Retain only terms attested by the quote when the rolling excerpt expires.
    var evidenceTerms: [String]? = nil
    // Optional for backward compatibility. Only set at a verified capture.
    fileprivate(set) var capturedRevision: String? = nil
}

private func exactAnnotationSnapshot(_ lhs: ReadingAnnotation, _ rhs: ReadingAnnotation) -> Bool {
    lhs.text.utf8.elementsEqual(rhs.text.utf8) &&
    lhs.quote.utf8.elementsEqual(rhs.quote.utf8) &&
    lhs.important == rhs.important &&
    lhs.subject.map { Array($0.utf8) } == rhs.subject.map { Array($0.utf8) } &&
    lhs.evidenceTerms.map { $0.map { Array($0.utf8) } } == rhs.evidenceTerms.map { $0.map { Array($0.utf8) } } &&
    lhs.capturedRevision.map { Array($0.utf8) } == rhs.capturedRevision.map { Array($0.utf8) }
}

@main struct Check {
    static func main() {
        let d = "e\u{301}", c = "\u{e9}"
        func annotation(text: String = "e\u{301}", quote: String = "e\u{301}", subject: String? = nil,
                        terms: [String]? = ["e\u{301}", "b"], revision: String? = nil,
                        star: Bool = true) -> ReadingAnnotation {
            ReadingAnnotation(text: text, important: star, quote: quote, subject: subject,
                              evidenceTerms: terms, capturedRevision: revision)
        }
        let a = annotation()
        precondition(exactAnnotationSnapshot(a, annotation(text: d, quote: d)))
        precondition(!exactAnnotationSnapshot(a, annotation(text: c)))
        precondition(!exactAnnotationSnapshot(a, annotation(quote: c)))
        precondition(!exactAnnotationSnapshot(a, annotation(subject: "")))
        precondition(!exactAnnotationSnapshot(annotation(terms: nil), annotation(terms: [])))
        precondition(!exactAnnotationSnapshot(a, annotation(terms: ["b", d])))
        precondition(!exactAnnotationSnapshot(a, annotation(terms: [c, "b"])))
        precondition(!exactAnnotationSnapshot(a, annotation(revision: "")))
        precondition(!exactAnnotationSnapshot(annotation(revision: d), annotation(revision: c)))
        precondition(!exactAnnotationSnapshot(a, annotation(star: false)))
        print("E02_ANNOTATION_SNAPSHOT_EXACT_OK=10")
    }
}
