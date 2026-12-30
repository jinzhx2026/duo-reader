import Foundation

// Concatenate exact extracted private WordPartAdmission in the same Swift file,
// not a ZIP/parser test.
@main
struct DOCXEmbeddingPathCaseFixtures {
    static func main() {
        let cases: [(String, Bool, Bool)] = [
            ("word/embeddings/note.xml", false, false),
            ("WORD/EMBEDDINGS/note.xml", true, false),
            ("word/Embeddings/note.xml", true, false),
            ("Word/embeddings/nested/note.xml", true, false),
            ("word/embeddings2/note.xml", true, true),
            ("WORD/EMBEDDINGS2/note.xml", true, true),
            ("word/media/image.png", true, true),
            ("word/document.xml", true, true),
            ("WORD/thing.BIN", false, false),
            ("word/embeddings2/thing.bin", false, false),
            ("other/word/embeddings/note.xml", true, true),
            ("word/embedding/note.xml", true, true),
        ]
        for (path, legacy, strict) in cases {
            let historical = !path.lowercased().hasSuffix(".bin") && !path.hasPrefix("word/embeddings/")
            precondition(historical == legacy)
            precondition(WordPartAdmission.allows(path) == legacy)
            precondition(WordPartAdmission.allows(path, strictEmbeddingPathCase: false) == legacy)
            precondition(WordPartAdmission.allows(path, strictEmbeddingPathCase: true) == strict)
        }
        print("DUO_DOCX_EMBEDDING_PATH_CASE_SOURCE_FIXTURE_OK")
    }
}
