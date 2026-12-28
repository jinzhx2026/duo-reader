// The imported editor has no existing explicit reassign-original action.
// A stored shorter or stale quote must not become the current full paragraph
// merely because the reader changes their own words or priority.
struct ImportedNoteSource {
    let quote: String
    let preservePersonal: Bool
    let sourceUnavailable: Bool

    init(current: String, prior: ReadingAnnotation?) {
        if let prior, !prior.quote.utf8.elementsEqual(current.utf8) {
            quote = prior.quote
            preservePersonal = true
            sourceUnavailable = !CuratedNoteQuote.isLiteral(prior.quote, in: current)
        } else {
            quote = current
            preservePersonal = false
            sourceUnavailable = false
        }
    }
}

