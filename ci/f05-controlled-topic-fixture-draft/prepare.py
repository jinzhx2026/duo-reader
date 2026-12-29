"""Source-only controlled F05 fixture preparation; invoke only in an isolated native fixture copy."""
from pathlib import Path

def prepare(controls, epub, inject):
    # Real existing glossary rows; second originals deliberately never visited.
    pairs = (
        ("番茄又称西红柿。", "苹果是一种水果。", "苹果是一种蔬菜。", "__ORIGINAL__", "__REPLACEMENT__"),
        ("西红柿又称番茄。", "苹果是一家科技公司。", "苹果是一家农业公司。", "__OTHER__", "__OTHER_CHANGED__"),
    )
    seed = """            let groups = ProcessInfo.processInfo.arguments.contains("-f04Groups")
            if groups {
                let terms = title == "菜园" ? ["番茄", "光合作用", "苹果"] : ["西红柿", "Photosynthesis", "苹果"]
                precondition(opened.paragraphs.count == 3)
                for i in terms.indices {
                    record.visit(ReadingWindow(count: opened.paragraphs.count, spread: false, anchor: i))
                    opened.capture(i, key: source.key, quote: opened.paragraphs[i], terms: [terms[i]], into: &record)
                }
            } else {
                precondition(!opened.paragraphs.isEmpty)
                record.visit(ReadingWindow(count: opened.paragraphs.count, spread: false, anchor: 0))
                opened.capture(0, key: source.key, quote: opened.paragraphs[0], terms: [], into: &record)
            }
            precondition(record.seen == (groups ? Set(0..<3) : Set([0])))
            precondition(record.page == 1 && record.bookmarks == [1])
"""
    save = "            record.save(key: source.key, store: .standard)\n"
    if controls.count(seed + save) != 1 or controls.count(save) != 1:
        raise ValueError("controlled F05 requires the exact strict disposable seed")
    for first, second, changed, original_token, replacement_token in pairs:
        if controls.count(original_token) != 1 or controls.count(replacement_token) != 1:
            raise ValueError("unexpected controlled F05 original token")
        controls = controls.replace(original_token, epub(first, second), 1)
        controls = controls.replace(replacement_token, epub(first, changed), 1)
    custom = """
            // Seeded fixture state only, not actual reader interaction.
            precondition(opened.paragraphs.count == 2)
            precondition(title == "菜园" || title == "词典")
            precondition(opened.paragraphs[0] == (title == "菜园" ? "番茄又称西红柿。" : "西红柿又称番茄。"))
            precondition(opened.paragraphs[1] == (title == "菜园" ? "苹果是一种水果。" : "苹果是一家科技公司。"))
            record.bookmarks = [0]
            record.visit(ReadingWindow(count: 2, spread: false, anchor: 0))
            opened.capture(0, key: source.key, quote: opened.paragraphs[0],
                           terms: ["番茄", "西红柿"], into: &record)
            if title == "菜园" {
                // Old personal note with a local exact quote but no verified provenance.
                // Never visit or give dwell to paragraph 1; never recertify this note.
                record.annotate(1, ReadingAnnotation(text: "F05旧笔记仅个人留存", important: true,
                    quote: opened.paragraphs[1], subject: "苹果"))
                precondition(record.notes[1]?.capturedRevision == nil)
                precondition(record.extracts?.contains(where: { $0.index == 1 }) != true)
            } else {
                // An independently unvisited complete original capture is not a committed row.
                opened.capture(1, key: source.key, quote: opened.paragraphs[1],
                               terms: ["苹果"], into: &record)
                let unvisited = record.extracts?.first { $0.index == 1 }
                precondition(unvisited?.capturedRevision == source.revision && unvisited?.dwellRevision == nil)
            }
            precondition(record.seen == [0])
            precondition(record.page == 1 && record.bookmarks == [0])
"""
    controls = controls.replace(seed + save, custom + save, 1)
    # Resolve the separate test source before mutating the disposable view.
    suite = Path("ci/f05-controlled-topic-fixture-draft/F05ControlledTopicTests.swift").read_text()
    # Keep the original fixture controls (same-length replacement/recovery).
    inject("StarAtlas", "        .sheet(isPresented: $showCitations) {", """
        .safeAreaInset(edge: .bottom) {
            if let citationStore { CitationFaultControls(store: citationStore) }
        }
        .sheet(isPresented: $showCitations) {""")
    with Path("DuoReaderUITests/F05ControlledTopicTests.swift").open("x") as out:
        out.write(suite)
    return controls
