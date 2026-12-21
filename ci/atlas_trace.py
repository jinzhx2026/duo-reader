"""Instrument the disposable target only. Leave production layout and actions in place."""
from pathlib import Path
import os


def instrument(inject):
    for folder, name in [("DuoReader", "AtlasLaunchTrace"), ("DuoReaderUITests", "AtlasRelaunchTests")]:
        with Path(folder, name + ".swift").open("x") as out:
            out.write(Path("ci", name + ".swift").read_text())
    inject("DuoReaderApp", "init() { LampVoice.warmImport() }",
           'init() { AtlasLaunchTrace.log("cold-init"); LampVoice.warmImport() }')
    inject("DuoReaderApp", "CitationAtlasFixture().environmentObject(collection)",
           r'''CitationAtlasFixture().environmentObject(collection)
                .onChange(of: phase, initial: true) { _, value in
                    AtlasLaunchTrace.log("phase=\(value)")
                }''')
    inject("LibraryView", 'ArchiveAudit.record("controls-ready")',
           'AtlasLaunchTrace.log("hall-ready"); ArchiveAudit.record("controls-ready")')
    inject("LibraryView", ".onChange(of: controlsReady) { _, enabled in",
           r'''.onChange(of: controlsReady, initial: true) { _, enabled in
                AtlasLaunchTrace.log("shelf-enabled=\(enabled) native=\(native) shown=\(shown) reading=\(reading)")''')
    inject("LibraryView", "    private func visitAtlas() {",
           r'''    private func visitAtlas() {
        AtlasLaunchTrace.log("visitAtlas enabled=\(controlsReady)")''')
    inject("LibraryView", "        showAtlas = true",
           '        AtlasLaunchTrace.log("present-atlas"); showAtlas = true')
    inject("StarAtlas", 'Button { showCitations = true } label: {',
           'Button { AtlasLaunchTrace.log("open-suggestions"); showCitations = true } label: {')
    if os.environ.get("ATLAS_MOUNT") == "true":
        assert os.environ.get("ATLAS_NOHALL") != "true"
        with Path("DuoReader/AtlasMountGate.swift").open("x") as out:
            out.write(Path("ci/AtlasMountGate.swift").read_text())
        inject("LibraryView", "struct LibraryView: View {", r'''struct LibraryView: View {
    @Environment(\.scenePhase) private var atlasPhase
    @State private var atlasMayMount = false'''.replace("atlasMayMount = false", "atlasMayMount = " + (
            "true" if os.environ.get("ATLAS_PAIR", "").startswith("original") else "false")))
        inject("LibraryView", "                    liveScene(geo.size)", '''
                    if !atlasMayMount {
                        AtlasMountGate(active: atlasPhase == .active, expected: geo.size) {
                            atlasMayMount = true
                        }
                        .frame(width: geo.size.width, height: geo.size.height)
                        .allowsHitTesting(false)
                    } else {
                        liveScene(geo.size)
                    }''')
        for event in ("assembling", "hall-start", "hall-end", "racks-start", "racks-end", "assembled", "scene-ready"):
            needle = f'ArchiveAudit.record("{event}")'
            inject("Shelf3DView", needle, f'AtlasLaunchTrace.log("reality-{event}"); ' + needle)
    if os.environ.get("ATLAS_NOHALL") == "true":
        inject("LibraryView", "                    liveScene(geo.size)", '''
                    if ProcessInfo.processInfo.environment["ATLAS_ARM"] == "after-direct" {
                        Color(white: 0.09).frame(width: geo.size.width, height: geo.size.height)
                            .onAppear {
                                AtlasLaunchTrace.log("DIAGNOSTIC-NO-3D")
                                revealHall()
                            }
                    } else {
                        liveScene(geo.size).onAppear { AtlasLaunchTrace.log("REAL-3D") }
                    }''')
    path = Path("DuoReader/LibraryView.swift")
    source = path.read_text()
    needle = '.accessibilityIdentifier("library-atlas")'
    assert source.count(needle) == 2
    path.write_text(source.replace(needle, needle + r'''
                .onGeometryChange(for: CGRect.self) { $0.frame(in: .global) } action: { frame in
                    AtlasLaunchTrace.log("atlas-frame=\(frame)")
                }'''))
