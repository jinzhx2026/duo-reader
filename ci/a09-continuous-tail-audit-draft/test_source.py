"""Exact reversible source-only A09 continuous measurement candidate checks."""
import argparse,hashlib,os,re,subprocess as sp,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
REF='12420626aeac95ab474eab73bca33363e1ddb399';TREE='ad5867a41a787b8b0041070ce609647ba12ea6f0'
SPREAD='DuoReader/SpreadReader.swift';CONT='DuoReader/ContinuousReader.swift'
PINS={SPREAD:'2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0',CONT:'1207f69f9c35a9315ce18b2ac5bac790c4c8a2b360624455f5bd1e7a85fcde49','DuoReader/ChapterPagination.swift':'f82f59bf496d5a72b4cf2913f09fc04c2b684fa4a9342ac1a9dd378a7b7e42bc','DuoReader/HingeBookWindow.swift':'8770c001807f378f4c3aa0506c2f7a612a46d8e9a63dde2e637dbda2ea7d301b','DuoReader/ReaderLayout.swift':'bbbb19ece7feccdeda32f6e30ef46f73dc7691626114ea06693daf724d857e54','DuoReader/ShelfView.swift':'1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8','DuoReader/ReadingRecord.swift':'40c79d5555da9e434909d1d8bac2b9c154ac77b8a302c0487e07d2e133402061'}
POST={SPREAD:'b15647c2c98a1416315903324257be3038b36921cf8b3334fa9e48a0e23b925e',CONT:'fa7d2197fdcb7f05b34db54e38e4db6272767be7b48238aa36cb3aedc3a2b6f8'}
FIXED='ci/a09-fixed-trail-draft/fixed-trail-caption.patch';FIXED_SHA='3a75e936334db52cfb67bdbe6716e0cf59ac169c783912c1f70a8f701f6de393';FIXED_POST='17ee24098ee805e3c5863181499e7fb94f1805da9f5dc6af8a6522f09a679439';UNION='55ea36ee2d67c77128767fe73370f4671705f9d91916aa8dc4937651898f4390'
FILES={'ContinuousTailAudit.swift':'9b60961ac0c23d9837b8ca3bc49fe34c5e8d2b1bb004411da22ef56a644fedb4','Probe.swift':'d6cdba0e59d30e247e919f67cde92e9f7320802bfb8ef22047d073b1156b962f','tail-audit.patch':'56a0e277d2b09a7ab02b7687b0b4607ff401028b26bba32a577101fd60663bbc'}
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],stderr=sp.STDOUT,timeout=120,umask=0o022)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def exact(repo,n,h):
    raw=git(repo,'show',REF+':'+n);need(sha(raw)==h,'exact pinned source '+n);return raw
def input_files():
    need(git(REPO,'show','-s','--format=%T',REF).decode().strip()==TREE,'exact formal tree')
    maps={n:exact(REPO,n,h) for n,h in PINS.items()};fixed=exact(REPO,FIXED,FIXED_SHA)
    for n,h in FILES.items():need(sha((HERE/n).read_bytes())==h,'handoff source pin '+n)
    return maps,fixed
def setup(root,maps):
    for n,raw in maps.items():p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o644)
def apply(root,p,reverse=False):
    a=['apply']+(['-R'] if reverse else [])+['--whitespace=error'];git(root,*a,'--check',str(p));git(root,*a,str(p))
def region(s,a,b):return s[s.index(a):s.index(b)]
def map_bytes(root,maps):return {n:(root/n).read_bytes() for n in maps}
class Tests(unittest.TestCase):
    def test_exact_scope_and_reversal(self):
        m,_=input_files()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);setup(root,m);p=HERE/'tail-audit.patch';scope={r.split(b'\t')[-1].decode() for r in git(root,'apply','--numstat','-z',str(p)).split(b'\0') if r};self.assertEqual(scope,{SPREAD,CONT});apply(root,p);post=map_bytes(root,m)
            self.assertEqual({n:sha(post[n]) for n in POST},POST);self.assertEqual({n:post[n] for n in m if n not in POST},{n:m[n] for n in m if n not in POST});apply(root,p,True);self.assertEqual(map_bytes(root,m),m)
    def test_fixed_candidate_commutes_both_orders(self):
        m,fixed=input_files();results=[]
        for order in (('audit','fixed'),('fixed','audit')):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);setup(root,m);f=root/'fixed.patch';f.write_bytes(fixed);paths={'audit':HERE/'tail-audit.patch','fixed':f}
                for k in order:apply(root,paths[k])
                post=map_bytes(root,m);self.assertEqual(sha(post[SPREAD]),UNION);self.assertEqual(sha(post[CONT]),POST[CONT]);results.append(post)
                for k in reversed(order):apply(root,paths[k],True)
                self.assertEqual(map_bytes(root,m),m)
        self.assertEqual(results[0],results[1])
    def test_exact_geometry_state_and_texture_source_preserved(self):
        m,_=input_files()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);setup(root,m);apply(root,HERE/'tail-audit.patch');a=m[SPREAD].decode();b=(root/SPREAD).read_text();c=m[CONT].decode();e=(root/CONT).read_text()
            for start,end in [('    private struct LeafLayout: Equatable {','    // The opening ceremony'),('    @MainActor private func renderLeaf(','    @ViewBuilder func pageSlot('),('    // Draw only inside surplus space.','    private func fixedPage(')]:self.assertEqual(region(a,start,end),region(b,start,end))
            self.assertEqual(a[a.index('    private func fixedPage('):],b[b.index('    private func fixedPage('):]);self.assertEqual(region(c,'    struct Metrics:','    private func reader('),region(e,'    struct Metrics:','    // A diagnostic only,'))
            self.assertEqual(c[c.index('            .frame(width: layout.size.width'):],e[e.index('            .frame(width: layout.size.width'):]);self.assertIn('pageView(i).frame(width: size.width, height: size.height)',b);self.assertIn('pageSlot(active ? leaf.underRight : (spread ? base + 1 : base))',b)
            self.assertEqual(b.count('CTFrameDraw(frame, cg)'),1);self.assertIn('!previewOnly && !active && !back && p == 0 && drag == 0 && landing == nil',b);self.assertIn('request.sourceRange == chapter.pages[i]',b);self.assertIn('edition.body.firstPrintedOffset(in: range)',e);self.assertIn('edition.body.sourcePage(at: first)',e);self.assertIn('trace, focusReading, !inserting, !showingPins, cueOffset == nil',e);self.assertNotIn('ContinuousTailAudit.observe',region(b,'    @MainActor private func renderLeaf(','    @ViewBuilder func pageSlot('))
    def test_negative_drift_wrong_branch_and_no_drawing(self):
        m,_=input_files();h=(HERE/'ContinuousTailAudit.swift').read_text()
        for guard in ('source == "api"','!stacked','let divider','spine == divider.midX','"-folioLab", "-innerprobe", "-flip"','extent == canvas','visible.location == expected.location','visible.length == expected.length','CTRunGetStatus(run).contains(.hasNonIdentityMatrix)','CTLineGetImageBounds(line, cg)','CTLineGetBoundsWithOptions(line, .useGlyphPathBounds)','observations.rows.count < 32'):
            self.assertIn(guard,h)
        for prohibited in ('CTFrameDraw(', 'CTLineDraw(', 'fill(', 'stroke(', 'UserDefaults', 'ReadingRecord', 'FileManager', 'scrollPosition', 'ImageRenderer'):
            self.assertNotIn(prohibited,h.replace('used for CTFrameDraw','used for original draw'))
        altered=bytearray(m[SPREAD]);altered[0]^=1
        with self.assertRaises(ValueError):need(sha(altered)==PINS[SPREAD],'source drift')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);setup(root,m);p=root/SPREAD;p.write_bytes(p.read_bytes().replace(b'    var chapterShift: CGFloat = 0',b'    var chapterShift: CGFloat = 1'));self.assertNotEqual(sha(p.read_bytes()),PINS[SPREAD]);
            with self.assertRaises(sp.CalledProcessError):apply(root,HERE/'tail-audit.patch')
if __name__=='__main__':
    import sys
    if len(sys.argv)<2:raise SystemExit('usage: test_source.py REPO [-v]')
    REPO=Path(sys.argv.pop(1)).resolve();unittest.main()
