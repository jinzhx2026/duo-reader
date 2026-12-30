// App-free fixture appended to each exact Word core; candidate compiled with -D CANDIDATE.
let args = CommandLine.arguments
precondition(args.count == 4, "fixture arguments")
let original = URL(fileURLWithPath: args[1]), alias = URL(fileURLWithPath: args[2])
let expected = try JSONDecoder().decode([String].self, from: Data(contentsOf: URL(fileURLWithPath: args[3])))
let beforeOriginal = try Data(contentsOf: original), beforeAlias = try Data(contentsOf: alias)
precondition(beforeOriginal != beforeAlias && expected.count == 29)
func same(_ actual: ImportedBook) {
    precondition(actual.paragraphs.map { Array($0.utf8) } == expected.map { Array($0.utf8) })
    precondition(actual.wordHeadings == [0:1,2:2])
}
same(try WordPackage.read(beforeOriginal, name: "HarborAnchorSentence"))
same(try WordPackage.read(beforeAlias, name: "HarborAnchorSentence"))
#if CANDIDATE
same(try WordPackage.read(beforeOriginal, name: "HarborAnchorSentence", strictEmbeddingPathCase: false))
same(try WordPackage.read(beforeAlias, name: "HarborAnchorSentence", strictEmbeddingPathCase: false))
same(try WordPackage.read(beforeOriginal, name: "HarborAnchorSentence", strictEmbeddingPathCase: true))
do {
    _ = try WordPackage.read(beforeAlias, name: "HarborAnchorSentence", strictEmbeddingPathCase: true)
    preconditionFailure("strict alias accepted")
} catch ImportedBook.Failure.invalid {}
#endif
let afterOriginal = try Data(contentsOf: original), afterAlias = try Data(contentsOf: alias)
precondition(afterOriginal == beforeOriginal && afterAlias == beforeAlias, "synthetic original changed")
#if CANDIDATE
print("DOCX WORD EMBEDDING CANDIDATE STRICT ALIAS REJECTED; EXACT ROWS UNCHANGED")
#else
print("DOCX WORD EMBEDDING STOCK ALIAS ACCEPTED; EXACT ROWS UNCHANGED")
#endif
