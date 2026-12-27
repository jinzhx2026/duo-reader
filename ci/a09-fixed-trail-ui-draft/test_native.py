"""Source-only exact UI37 and synthetic actual-receipt shape negative tests."""
import copy, json, math, os, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path
import prepare as p
import replay as r
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
BASE=p.FREEZE
def fixture():
    rows=[]
    for i,s in enumerate(r.SEQUENCE):
        obj={"epoch":100+i*10};kind=s[0]
        if kind=="A09_TRAIL":
            _,stage,anchor,left,marks=s
            obj.update(stage=stage,anchor=anchor,left=left,marks=marks,caption=f"阅读位置 {100*left//12}%   ·   至此重点 {marks} 处",captionFrame=[22,545,200,16],
                       feedback=f"source=api status=open deg=180 size=951x669 axis=vertical seam=475.5 inset=12 bar=none mode=book anchor={anchor} pages={left},{left+1} tools=horizontal",
                       appFrame=[0,0,669,951],hinge=math.pi,ink={},footers={})
            for page in (left,left+1):
                x=22 if page==left else 510
                for j,text in enumerate(r.INK[page]):obj["ink"][f"ink-{page-1}-{j}"]={"label":text,"frame":[x,120+j*90,380,80]}
                obj["footers"][f"page-{page}"]={"label":f"{page} / 12","frame":[x,619,60,18]}
        elif kind=="A09_NOTE":
            _,page,important,text=s;obj.update(page=page,important=important,text=text,quote=r.INK[page][0])
        elif kind=="A09_JUMP":obj.update(page=s[1])
        else:obj.update(anchor=1)
        rows.append((kind,obj))
    return rows
def record():
    return dict(page=0,bookmarks=[],visited=[0,1,8,9],annotations={str(n):dict(text=t,important=i,quote=q) for n,(i,t,q) in r.NOTE_IDS.items()})
def log(rows):return "\n".join(k+" "+json.dumps(v,ensure_ascii=False) for k,v in rows)+"\n"
class Tests(unittest.TestCase):
    def test_exact_geometry_and_record(self):
        out=r.replay(log(fixture()),json.dumps(record()).encode())
        self.assertEqual(out["stages"]["ordinary-not-important"]["marks"],0)
        self.assertEqual(out["stages"]["right-future-important"]["marks"],0)
        self.assertEqual(out["stages"]["jump-position-with-prior-important"]["positionPercent"],75)
        self.assertEqual(out["record"]["positionPercent"],8);self.assertEqual(out["record"]["seenPercent"],33)
        self.assertEqual(out["record"]["seen"],[0,1,8,9]);self.assertEqual(out["visualReview"],"pending")
    def test_geometry_and_actual_record_negatives(self):
        for modify in (
            lambda a:a[0][1].update(caption="本书进度 8% · 已标记 0 处"),
            lambda a:a[0][1].update(captionFrame=[500,545,200,16]),
            lambda a:a[0][1].update(captionFrame=[20,150,200,16]),
            lambda a:a[2][1]["ink"]["ink-0-0"]["frame"].__setitem__(0,40),
            lambda a:a[4][1].update(caption="阅读位置 8% · 至此重点 1 处"),
            lambda a:a[6][1].update(feedback=a[6][1]["feedback"].replace("source=api","source=fixture")),
            lambda a:a[7][1].update(page=8),lambda a:a[10][1].update(epoch=101),lambda a:a.pop(),
        ):
            rows=fixture();modify(rows)
            with self.assertRaises(ValueError):r.evaluate(log(rows))
        for modify in (
            lambda a:a["visited"].append(2),lambda a:a["visited"].append(1),lambda a:a["annotations"]["0"].update(important=True),
            lambda a:a["annotations"]["1"].update(text="unexpected"),lambda a:a["annotations"]["8"].update(quote="wrong"),lambda a:a.update(page=8),lambda a:a.update(continuous=0),
        ):
            raw=record();modify(raw)
            with self.assertRaises(ValueError):r.validate_final_record(json.dumps(raw).encode())
    def test_exact_source37_without_instrumentation(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git=lambda *a:sp.check_output(["git","-C",str(root),*a],timeout=120)
            git("checkout","-q","--detach",BASE)
            d=root/p.DIR;d.mkdir()
            for n in HERE.iterdir():
                if n.is_file():shutil.copy(n,d/n.name)
            git("add",p.DIR);git("-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","Synthetic exact A09 UI source")
            ref=git("rev-parse","HEAD").decode().strip();cmd=[sys.executable,"-I","-B",str(d/"prepare.py")]
            for mode in ("check","prepare","verify"):sp.run([*cmd,mode,"--ref",ref],cwd=root,check=True,timeout=180)
            saved=Path.cwd();os.chdir(root)
            try:
                old,follow,g,m=p.load(root,ref);self.assertEqual(len(m),37);self.assertEqual(p.mapsha({n:h for n,h in m.items() if n!=p.UI}),p.MAP36)
                test=(root/p.UI).read_text();self.assertIn("hinge.angle = .pi",test);self.assertIn("ink.doubleTap()",test)
                self.assertIn("captions.count == 1",test);self.assertIn("valid(cf, left: true)",test);self.assertIn("createNote(page: 9",test)
                for excluded in ("-folioLab","-reader","UserDefaults","launchEnvironment","simctl","-studySample"):
                    self.assertNotIn(excluded,test)
                old.verify_prepared(root,ref,follow,g)
                altered=root/"DuoReader/SpreadReader.swift";raw=altered.read_bytes();altered.write_bytes(raw+b"\n")
                with self.assertRaises(RuntimeError):old.verify_prepared(root,ref,follow,g)
                altered.write_bytes(raw)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),37)
            finally:os.chdir(saved)
if __name__=="__main__":unittest.main()
