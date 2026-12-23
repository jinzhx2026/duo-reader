"""Disposable F05 build only. No seeded reading records."""
from pathlib import Path
import base64
import hashlib
import os


def prepare(inject, epub):
    lines = ["清晨的灯塔照亮旧港外的航道，远方的白帆正在穿过薄雾。",
             "第二段的风吹过安静的海湾，远处的小船正在等待涨潮。",
             "第三段的灯塔指向南岸码头。"] + [f"港口观察记录第{i}段，潮水缓缓退出石阶。" for i in range(4, 41)]
    wide = os.environ.get("E06_WIDE") == "1"
    if wide:
        lines[1] = "海风掠过浮标。"
        lines[2] = "第三段的灯塔指向南岸码头，守塔人翻开蓝色航海日志，逐一核对潮汐表上的记号。等到晨雾散去，他才看清两艘渔船正沿防波堤驶入港湾。"
    original = epub(lines[0], "</p><p>".join(lines[1:]))
    changed = epub(lines[0], "</p><p>".join(lines[1:]).replace("南岸", "北岸"))
    raw = base64.b64decode(original)
    assert len(raw) == len(base64.b64decode(changed)) and changed != original
    for name, target in [("E06ReaderTests.swift", "DuoReaderUITests"), ("E06ReaderFixture.swift", "DuoReader")]:
        src = Path("ci", name).read_text().replace("__THIRD__", lines[2])
        src = src.replace("__WIDE__", str(wide).lower()).replace("__REPLACED__", lines[2].replace("南岸", "北岸"))
        src = src.replace("__ID__", hashlib.sha256(raw).hexdigest())
        with Path(target, name).open("x") as out:
            out.write(src.replace("__A__", original).replace("__B__", changed))
    inject("CollectionStore", 'appendingPathComponent("IsolatedF03")', 'appendingPathComponent("IsolatedE06")')
    inject("DuoReaderApp", 'Text("F03").task { await collection.checkPassageLifecycle() }',
           'E06Fixture(store: collection) { libraryRoot }.environmentObject(collection)')
    inject("StarAtlas", "case .notes: notes",
           "case .notes: notes.safeAreaInset(edge: .bottom) { if let citationStore { E06Files(store: citationStore) } }")
    inject("PersonalShelf", "guard paragraphs.indices.contains(i) else { return }\n        reading.paragraphCount",
           "guard paragraphs.indices.contains(i) else { return }\n        E06Audit.move(i)\n        reading.paragraphCount")
    needle = "afterDwell: true, into: &reading)\n            reading.save(key: volume.storageKey, store: .standard)"
    inject("PersonalShelf", needle, needle + "\n            E06Audit.commit(i)")
    needle = "if let position { keep(position) }"
    inject("PersonalShelf", needle, needle + "\n                E06Audit.route(volume, citedParagraph, position, reading, paragraphs)")
    needle = "reading = ReadingRecord.load(key: volume.storageKey, count: paragraphs.count, store: .standard)"
    inject("PersonalShelf", needle,
           'if ProcessInfo.processInfo.arguments.contains("-e06Reopen") { E06Audit.unchanged() }\n                ' + needle)

    # Disposable observation only. Measure the stack before and after its own padding.
    inject("PersonalShelf", "struct VolumeText: View {", """struct VolumeText: View {
    @State private var probeInteraction = false
    @State private var probeSettled = false
    @State private var probeInset: CGFloat = -1
    @State private var probeStack: CGFloat = -1
    @State private var probeLine: CGFloat = -1
    private var probeValue: String {
        let anchor = "anchor-" + String(readingAnchor ?? -1)
        return [anchor, String(Double(probeInset)), String(Double(probeStack)), String(Double(probeLine)), probeSettled ? "settled" : "pending"].joined(separator: "|")
    }""")
    inject("PersonalShelf", "}.scrollTargetLayout().padding()", """}.scrollTargetLayout()
                        .onGeometryChange(for: CGFloat.self) { $0.frame(in: .global).minY } action: { probeLine = $0 }
                        .padding()
                        .onGeometryChange(for: CGFloat.self) { $0.frame(in: .global).minY } action: { probeStack = $0 }""")
    needle = ".scrollPosition(id: $position, anchor: .top)"
    inject("PersonalShelf", needle, needle + """
                    .onScrollGeometryChange(for: CGFloat.self) { $0.contentInsets.top } action: { _, top in probeInset = top }
                    .onScrollPhaseChange { before, after, context in
                        guard E06Audit.seed else { return }
                        let g = context.geometry
                        print("E06 phase", E06Audit.now, before, after, "anchor", position ?? -1,
                              "offset", g.contentOffset.y, "inset", g.contentInsets.top,
                              "visible", g.visibleRect, "stack", probeStack, "line", probeLine)
                        if after == .interacting { probeInteraction = true }
                        probeSettled = probeInteraction && after == .idle
                    }
                    .onChange(of: position) { old, new in
                        if E06Audit.seed {
                            print("E06 binding", E06Audit.now, old ?? -1, new ?? -1, probeStack, probeLine)
                        }
                    }""")
    inject("PersonalShelf", 'PaperMargin(id: "owned-tools", value: volume.title)',
           'PaperMargin(id: "owned-tools", value: probeValue)')

    # Observe identified row layout and SwiftUI's visible target IDs, without writing position.
    needle = "                                    .id(i)"
    inject("PersonalShelf", needle, """                                    .onGeometryChange(for: CGRect.self) { proxy in
                                        proxy.frame(in: .global)
                                    } action: { rect in
                                        E06Audit.sample(i, rect)
                                    }
""" + needle)
    needle = ".scrollPosition(id: $position, anchor: .top)"
    inject("PersonalShelf", needle, needle + """
                    .onGeometryChange(for: CGRect.self) { $0.frame(in: .global) } action: { rect in
                        E06Audit.viewport = rect
                    }
                    .onScrollGeometryChange(for: EdgeInsets.self) { $0.contentInsets } action: { _, edges in
                        E06Audit.edges = edges
                    }
                    .onScrollTargetVisibilityChange(idType: Int.self, threshold: 0.5) { ids in
                        if E06Audit.seed { print("E06 visible50", E06Audit.now, ids.sorted()) }
                    }""")
    for event in ["phase", "binding"]:
        needle = 'print("E06 ' + event + '", E06Audit.now'
        inject("PersonalShelf", needle, 'E06Audit.dumpRows("' + event + '")\n                        ' + needle)

    if os.environ.get("E06_EARLY") == "1":
        needle = "let i = ticket.index"
        inject("PersonalShelf", needle, needle + "\n            E06Audit.timerStarted(i)")
