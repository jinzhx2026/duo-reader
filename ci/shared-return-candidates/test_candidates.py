"""Static model and exact-source checks; not a SwiftUI/native run."""
import itertools
from pathlib import Path
import subprocess
import unittest
import build_candidates as c

class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before={p:Path(p).read_text() for p in c.PRE}
        cls.after=c.leaf_gate(cls.before)
        cls.l=cls.after["DuoReader/LibraryView.swift"]
        cls.s=cls.after["DuoReader/ShelfView.swift"]
        cls.old_l=cls.before["DuoReader/LibraryView.swift"]
        cls.old_s=cls.before["DuoReader/ShelfView.swift"]
        cls.j=Path(c.JACKET).read_text()

    def test_exact_post_and_each_drift(self):
        self.assertEqual(c.sha(self.l),"90b3c1ed0e8cddba194461b448349767f6a636661b8aec97f7a3b60683dbf6e0")
        self.assertEqual(c.sha(self.s),"81c4f1816fd52acc69a2b5e5f32d18ebd09fae31a6ea37b82796ba24cc4ed749")
        self.assertEqual(c.sha(c.jacket(self.j)),"f6d9c1fee1f4d931f94fb58fcf3c317ab6ebcb9f23d3ff1f3a59cadef3b2039c")
        for path in c.PRE:
            bad=dict(self.before); bad[path]+="\n"
            with self.assertRaisesRegex(RuntimeError,"preimage drift"):
                c.leaf_gate(bad)
        with self.assertRaisesRegex(RuntimeError,"jacket preimage drift"):
            c.jacket(self.j+"\n")

    def test_exact_gate_source_and_all_boolean_states(self):
        self.assertIn("readerTransitionActive: opening != nil || closing != nil",self.s)
        self.assertIn("reading: opened != nil",self.s)
        self.assertIn("!arriving && !reading && !readerTransitionActive && hallReady != nil && selected == nil",self.l)
        self.assertIn("private var selected: Book? { returning ?? flying }",self.l)
        self.assertIn("let shown = native && controlsReady",self.l)
        for native,arriving,opened,opening,closing,hall,flying,returning in itertools.product((False,True),repeat=8):
            selected=flying or returning
            old_outer=not(arriving or opened or opening or closing)
            old_inner=not arriving and hall and not selected
            old_effective=old_outer and old_inner
            new=not(arriving or opened or opening or closing) and hall and not selected
            self.assertEqual(old_effective,new)
            # Old bars were visually controlled by inner readiness and reading;
            # outer ancestor blocked input. New bars only exist when accessible.
            self.assertEqual(native and old_effective and not opened,native and new)
            if arriving or opened or opening or closing or selected or not hall:
                self.assertFalse(new)

    def test_stable_navigation_host_leaf_scopes_no_modal_changes(self):
        self.assertIn("NavigationStack { gallery }",self.l)
        self.assertNotIn(".accessibilityHidden(splash ||",self.s)
        self.assertNotIn(".allowsHitTesting(!splash &&",self.s)
        self.assertEqual(self.l.count(".allowsHitTesting(controlsReady)"),2)
        self.assertEqual(self.l.count(".accessibilityHidden(!controlsReady)"),2)
        self.assertIn("liveScene(geo.size)\n                    }\n                }\n                .allowsHitTesting(controlsReady)",self.l)
        self.assertIn(".opacity(hallReady != nil && (selected == nil || retrieveDemo || bookSeated) ? 1 : 0)",self.l)
        self.assertNotIn(".id(controlsReady)",self.l)
        self.assertEqual(self.l.count('.accessibilityIdentifier("personal-shelf")'),1)
        self.assertIn("guard controlsReady else { return }",self.l)
        self.assertNotIn("NavigationLink(",self.l)
        self.assertNotIn(".navigationDestination(",self.l)
        # No presentation bindings or onDismiss flows are added, removed or changed.
        body=lambda v:v[v.index("    var body: some View {",v.index("struct LibraryView")):v.index("    private var gallery: some View")]
        self.assertEqual(body(self.old_l),body(self.l))
        sheets=lambda v:v[v.index("        .sheet(isPresented: $personalOpen"):v.index("    private var shelfBookmarks")]
        self.assertEqual(sheets(self.old_l),sheets(self.l))
        # Native toolbar content and every action are exactly unchanged.
        toolbar=lambda v:v[v.index("            .toolbar {"):v.index("            .onChange(of: shelfData")]
        self.assertEqual(toolbar(self.old_l),toolbar(self.l))
        self.assertIn("if shown {",toolbar(self.l))

    def test_return_clock_gestures_and_reader_gate_untouched(self):
        for a,b in (
            ("    private func liveScene(", "    var body: some View"),
            ("            .task(id: returning?.id)", "            .task(id: flying?.id)"),
            ("            .task(id: flying?.id)", "        .sheet(isPresented: $personalOpen"),
            ("    private func fly(", "private struct HallNavigator"),
        ):
            segment=lambda v:v[v.index(a):v.index(b,v.index(a))]
            self.assertEqual(segment(self.old_l),segment(self.l))
        # Transition and reader branches unchanged; library-only host modifiers removed.
        start="                // Preserve the sensor subscription"
        self.assertEqual(self.old_s[self.old_s.index(start):],self.s[self.s.index(start):])
        self.assertEqual(self.s.count(".allowsHitTesting(closing == nil)"),3)
        self.assertIn("closing = book",self.s)
        self.assertIn("returning = book\n                    closing = nil",self.s)
        new=c.jacket(self.j)
        self.assertIn(".accessibilityHidden(true)\n",new)
        self.assertIn(".allowsHitTesting(false)\n        .onAppear",new)
        self.assertEqual(new[new.index("        .onAppear"):],self.j[self.j.index("        .onAppear"):])

    def test_patch_paths_disjoint_and_applicable(self):
        root=Path(__file__).resolve().parent
        paths=[]
        for name in ("leaf-gate.patch","closing-jacket.patch"):
            p=root/name
            subprocess.run(["git","apply","--check","--whitespace=error",str(p)],check=True)
            raw=subprocess.check_output(["git","apply","--numstat","-z",str(p)])
            paths.append({r.split(b"\t",2)[-1].decode() for r in raw.split(b"\0") if r})
        self.assertEqual(paths,[set(c.PRE),{c.JACKET}])
        self.assertFalse(paths[0]&paths[1])

if __name__=="__main__":
    unittest.main()
