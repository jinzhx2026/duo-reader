"""Only for the isolated 2-book navigation test; production has no fault controls."""
import base64
import hashlib
from pathlib import Path

def prepare(controls, epub, inject):
    test = Path("ci/BookSourceTests.swift").read_text()
    def garden(season):
        rest = [season + "日菜园。"] + [f"自编菜园第{i}段。" for i in range(3, 24)]
        return epub("番茄又称西红柿。", "</p><p>".join(rest))
    left = garden("夏")
    right = epub("西红柿又称番茄。", "自编词典。")
    controls = controls.replace("__ORIGINAL__", left).replace("__REPLACEMENT__", garden("冬"))
    controls = controls.replace("__OTHER__", right)
    for key, data in [("__LEFT_KEY__", left), ("__RIGHT_KEY__", right)]:
        test = test.replace(key, hashlib.sha256(base64.b64decode(data)).hexdigest())
    with Path("DuoReaderUITests/BookSourceTests.swift").open("x") as out:
        out.write(test)
    needle = 'if ProcessInfo.processInfo.arguments.contains("-f04Groups") {'
    assert controls.count(needle) == 1
    controls = controls.replace(needle, """
            if title == "菜园" {
                precondition(opened.paragraphs.count == 23)
                for i in 0..<23 {
                    if i != 21 {
                        record.visit(ReadingWindow(count: 23, spread: false, anchor: i))
                    }
                    if i == 20 || i == 22 {
                        record.remember(i, text: opened.paragraphs[i], terms: [],
                                        verifiedRevision: i == 20 ? nil : "import-1:obsolete")
                    } else {
                        opened.capture(i, key: source.key, quote: opened.paragraphs[i], terms: ["菜园"], into: &record)
                    }
                }
            } else if title == "词典" {
                record.visit(ReadingWindow(count: 2, spread: false, anchor: 0))
                opened.capture(0, key: source.key, quote: opened.paragraphs[0], terms: ["番茄"], into: &record)
            } else """ + needle)
    # The detail view is recreated when the volume leaves the library.
    # Derive restore eligibility from the real bin, not transient @State.
    controls = controls[:controls.index("    var body: some View {")] + """
    var body: some View {
        HStack {
            if onSource {
                let digest = Self.id(Self.right)
                if store.index.bin.contains(where: { $0.id == digest }) {
                    Button("恢复在馆") { precondition(store.recover([digest])) }
                        .accessibilityIdentifier("fixture-recover")
                } else {
                    Button("右册退馆") { precondition(store.archive([digest])) }
                        .accessibilityIdentifier("fixture-archive")
                }
            } else if changed != nil {
                Button("还原原件") { try! replace("left", restore: true) }
                    .accessibilityIdentifier("fixture-restore")
            } else {
                Button("替换左册") { try! replace("left", restore: false) }
                    .accessibilityIdentifier("fixture-left")
            }
        }
        .buttonStyle(.bordered).padding(4).background(.regularMaterial)
    }
}
"""
    controls = controls.replace("    let store: CollectionStore", "    @ObservedObject var store: CollectionStore\n    let onSource: Bool")
    for label, flag in [("volume.title", "false"), ('"原文出处"', "true")]:
        title = ".navigationTitle(" + label + ")"
        inject("AtlasBookDirectory", title,
               ".safeAreaInset(edge: .bottom) { CitationFaultControls(store: store, onSource: " + flag + ") }\n        " + title)
    return controls
