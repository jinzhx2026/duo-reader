"""Two isolated EPUBs share labels and a paragraph number but not a source."""
from pathlib import Path

def prepare(controls, epub, inject):
    for side, title in [("left", "菜园"), ("right", "词典")]:
        quote = "晴芒与鹭纹见于" + title + "。"
        for changed in (False, True):
            token = (("__ORIGINAL__", "__REPLACEMENT__") if side == "left"
                     else ("__OTHER__", "__OTHER_CHANGED__"))[int(changed)]
            controls = controls.replace(token, epub(quote, ("冬" if changed else "夏") + "日旧笺。"))
    start = controls.index('            if ProcessInfo.processInfo.arguments.contains("-f04Groups")')
    end = controls.index("            record.save", start)
    controls = controls[:start] + """
            precondition(opened.paragraphs.count == 2)
            record.bookmarks = [0]
            record.visit(ReadingWindow(count: 2, spread: false, anchor: 0))
            opened.capture(0, key: source.key, quote: opened.paragraphs[0],
                           terms: ["晴芒", "鹭纹"], into: &record)
            // Old term remains in the directory but cannot supply a citation.
            record.remember(1, text: opened.paragraphs[1], terms: ["旧笺"])
""" + controls[end:]
    controls = controls[:controls.index("                Button(\"右册退馆\")")] + """
            }
        }.buttonStyle(.bordered).font(.caption).padding(2).background(.regularMaterial)
    }
}
"""
    inject("StarAtlas", "        .sheet(isPresented: $showCitations) {", """
        .safeAreaInset(edge: .bottom) {
            if let citationStore { CitationFaultControls(store: citationStore) }
        }
        .sheet(isPresented: $showCitations) {""")
    with Path("DuoReaderUITests/TopicReturnTests.swift").open("x") as out:
        out.write(Path("ci/TopicReturnTests.swift").read_text())
    return controls
