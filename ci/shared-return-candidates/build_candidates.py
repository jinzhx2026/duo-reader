"""Build independent, pinned candidate patches from exact current product. No checkout edits."""
import hashlib
from pathlib import Path
import difflib
import sys

OUT=Path(__file__).resolve().parent
PRE={
    "DuoReader/LibraryView.swift":"34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1",
    "DuoReader/ShelfView.swift":"1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8",
}
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def replace_one(s,a,b):
    if s.count(a)!=1: raise RuntimeError("exact source drift: "+repr(a[:80]))
    return s.replace(a,b)

def leaf_gate(src):
    for p,h in PRE.items():
        if sha(src[p])!=h: raise RuntimeError("preimage drift "+p)
    l=src["DuoReader/LibraryView.swift"]
    s=src["DuoReader/ShelfView.swift"]
    s=replace_one(s,
        "LibraryView(arriving: splash, hallReady: $hallReady, reading: opened != nil, returning: $returning) { book, target in",
        """LibraryView(arriving: splash, hallReady: $hallReady, reading: opened != nil,
                                returning: $returning, readerTransitionActive: opening != nil || closing != nil) { book, target in""")
    s=replace_one(s,
        """                    .accessibilityHidden(splash || opened != nil || opening != nil || closing != nil)
                    .allowsHitTesting(!splash && opened == nil && opening == nil && closing == nil)
""", "")
    l=replace_one(l,
        "    @Binding var returning: Book?\n",
        """    @Binding var returning: Book?
    // The library's NavigationStack stays mounted while another surface covers it.
    // Gate its actual scene and controls instead of disabling the navigation host.
    var readerTransitionActive = false
""")
    l=replace_one(l,
        "    private var controlsReady: Bool { !arriving && hallReady != nil && selected == nil }",
        """    private var controlsReady: Bool {
        !arriving && !reading && !readerTransitionActive && hallReady != nil && selected == nil
    }""")
    l=replace_one(l,
        "            let shown = native && controlsReady && !reading",
        "            let shown = native && controlsReady")
    a="""                Color(red: 0.004, green: 0.008, blue: 0.015)
                if retrieveDemo || entranceDemo || shelfDemo {
                    DemoTimeline { t in
                        let view: ArchiveCourse = shelfDemo ? .demonstration(t)
                            : (entranceDemo ? .entrance(t) : ArchiveCourse())
                        let transit = BookTransit.demonstration(retrieveDemo ? t : 0)
                        scene(geo.size, from: view, transit: transit, checkpoint: (retrieveDemo || shelfDemo) ? t : nil)
                    }
                } else {
                    liveScene(geo.size)
                }"""
    b="""                Color(red: 0.004, green: 0.008, blue: 0.015)
                    .accessibilityHidden(true)
                    .allowsHitTesting(false)
                Group {
                    if retrieveDemo || entranceDemo || shelfDemo {
                        DemoTimeline { t in
                            let view: ArchiveCourse = shelfDemo ? .demonstration(t)
                                : (entranceDemo ? .entrance(t) : ArchiveCourse())
                            let transit = BookTransit.demonstration(retrieveDemo ? t : 0)
                            scene(geo.size, from: view, transit: transit, checkpoint: (retrieveDemo || shelfDemo) ? t : nil)
                        }
                    } else {
                        liveScene(geo.size)
                    }
                }
                .allowsHitTesting(controlsReady)
                .accessibilityHidden(!controlsReady)"""
    l=replace_one(l,a,b)
    l=replace_one(l,
        "                    .ignoresSafeArea().allowsHitTesting(false)",
        "                    .ignoresSafeArea().allowsHitTesting(false).accessibilityHidden(true)")
    l=replace_one(l,
        "                        .opacity(hallReady != nil && (selected == nil || retrieveDemo || bookSeated) ? 1 : 0)",
        """                        .opacity(hallReady != nil && (selected == nil || retrieveDemo || bookSeated) ? 1 : 0)
                        // Preview remains visible but cannot receive touch or accessibility input.
                        .allowsHitTesting(controlsReady)
                        .accessibilityHidden(!controlsReady)""")
    l=replace_one(l,
        """            .allowsHitTesting(controlsReady)
            .accessibilityHidden(!controlsReady)
            .onChange(of: controlsReady) { _, enabled in""",
        """            .onChange(of: controlsReady) { _, enabled in""")
    l=replace_one(l,
        """        return HStack(spacing: 0) {
            Button {
                editing = false
                resumePersonalTour = cruising""",
        """        return HStack(spacing: 0) {
            Button {
                guard controlsReady else { return }
                editing = false
                resumePersonalTour = cruising""")
    l=replace_one(l,
        """            // The returning book previews the controls before interaction resumes.
            // Give the live target a fresh identity after that disabled preview.
            .id(controlsReady)
""",
        """            // Preserve the actual button's identity through the disabled return preview.
""")
    return {"DuoReader/LibraryView.swift":l,"DuoReader/ShelfView.swift":s}

JACKET="DuoReader/ClosingJacket.swift"
JACKET_PRE="9717458bb842db7ceaeb6740cf5224a173c7ce6a2925898149601793d2839abb"
def jacket(src):
    if sha(src)!=JACKET_PRE: raise RuntimeError("jacket preimage drift")
    return replace_one(src,
        "        .accessibilityHidden(true)\n        .onAppear {",
        """        .accessibilityHidden(true)
        // A closing board is purely visual, including at zero blend opacity.
        // The reader and library own their interaction gates during the transition.
        .allowsHitTesting(false)
        .onAppear {""")

def patch(before,after):
    lines=[]
    for p,a in before.items():
        b=after[p]
        lines += [f"diff --git a/{p} b/{p}\n"]
        lines += list(difflib.unified_diff(a.splitlines(True),b.splitlines(True),f"a/{p}",f"b/{p}"))
    return "".join(lines)

def main():
    before={p:Path(p).read_text() for p in PRE}
    after=leaf_gate(before)
    print("leaf post", {p:sha(s) for p,s in after.items()})
    out=patch(before,after)
    (OUT/"leaf-gate.patch").write_text(out)
    orig=Path(JACKET).read_text()
    revised=jacket(orig)
    print("jacket pre",JACKET_PRE,"post",sha(revised))
    (OUT/"closing-jacket.patch").write_text(patch({JACKET:orig},{JACKET:revised}))
if __name__=="__main__":
    main()
