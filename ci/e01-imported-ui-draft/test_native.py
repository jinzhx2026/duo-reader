"""Exact source reconstruction, donor and synthetic marker counterexamples; no actual Swift or UI."""
import copy,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import prepare as p
import replay as r
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
def rows():
    out=[]
    for i,(kind,s) in enumerate(r.SEQ):
        t=100+i
        if kind=="D09":out.append((kind,s,t));continue
        movement=50 if s in ("after-scroll","before-note","before-reopen","returned") else 0
        row=dict(stage=s,epoch=t,viewport=[0,0,402,874],earlier=[16,30-movement,370,170],target=[16,216-movement,370,680],point=[201,264-movement],index=1,earlierIndex=0)
        out.append((kind,row,t))
    return out
def log(raw):
    return "\n".join(("D09 %s %s"%(s,t)) if k=="D09" else k+" "+json.dumps(s) for k,s,t in raw)+"\n"
class Tests(unittest.TestCase):
    def test_marker_sequence(self):
        result=r.evaluate(log(rows()))
        self.assertEqual(result["exactIndex"],1)
        self.assertEqual(result["scrollMovement"],50)
        self.assertEqual(result["visualReview"],"pending")
        self.assertFalse(result["actualActiveScrollCallback"])
    def test_wrong_row_offscreen_duplicate_no_scroll(self):
        mutations=[lambda a:a[9][1].update(index=0),lambda a:a[9][1].update(point=[200,100]),lambda a:a[9][1].update(point=[10,500]),lambda a:a[9][1].update(earlier=[16,-270,370,180]),lambda a:a[9][1].update(target=[16,870,370,500]),lambda a:a[14][1].update(target=[16,216,370,680]),lambda a:a.insert(10,a[9]),lambda a:a.pop(11),lambda a:a.reverse(),lambda a:a[9][1].update(earlierIndex=True)]
        for mutate in mutations:
            bad=copy.deepcopy(rows());mutate(bad)
            with self.assertRaises(ValueError):r.evaluate(log(bad))
    def test_raw_actual_state_contract_counterexamples(self):
        raw=(HERE/"E01HarborLong.txt").read_bytes(); digest=p.PINS[p.FIXTURE]
        catalog={"volumes":[dict(id=digest,title="E01HarborLong",file=digest+".txt",source=None)]}
        note=dict(text="E01 exact second paragraph note",quote=raw.decode().splitlines()[1],important=False,capturedRevision="import-1:"+digest)
        record={"paragraphCount":3,"annotations":{"1":note}}
        def state(cat=catalog,rec=record,original=raw):
            return r.verify_state(raw,original,json.dumps(cat).encode(),plistlib.dumps({"owned."+digest:json.dumps(rec).encode()}))
        self.assertEqual(state()["quoteLength"],340)
        for mutate in (lambda x:x["annotations"].update({"0":note}),lambda x:x["annotations"]["1"].update(quote=raw.decode().splitlines()[0]),lambda x:x["annotations"]["1"].update(capturedRevision="other"),lambda x:x.update(paragraphCount=4)):
            wrong=copy.deepcopy(record);mutate(wrong)
            with self.assertRaises(ValueError):state(rec=wrong)
        with self.assertRaises(ValueError):state(original=raw+b" ")
        with self.assertRaises(ValueError):state(cat={"volumes":[catalog["volumes"][0]]*2})
    def test_exact_source_37_donor_replay_and_drift(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git=lambda *a:sp.check_output(["git","-C",str(root),*a],timeout=90)
            git("checkout","-q","--detach",p.FREEZE)
            folder=root/p.DIR;folder.mkdir()
            for n in HERE.iterdir():
                if n.is_file():shutil.copy(n,folder/n.name)
            git("add",p.DIR);git("-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","Synthetic E01 UI")
            ref=git("rev-parse","HEAD").decode().strip()
            cmd=[sys.executable,"-I","-B",str(folder/"prepare.py")]
            donor=Path(td)/"donor"
            for mode,args in [("check",[]),("donor",["--out",str(donor)]),("prepare",[]),("verify",[])]:
                sp.run([*cmd,mode,"--ref",ref,*args],cwd=root,check=True,timeout=180)
            oldcwd=Path.cwd();os.chdir(root)
            try:
                old,follow,g,finalmap=p.load(root,ref)
                self.assertEqual(len(finalmap),37)
                self.assertEqual(p.mapsha({n:h for n,h in finalmap.items() if n!=p.UI}),p.MAP36)
                self.assertEqual(p.sha((root/p.UI).read_bytes()),finalmap[p.UI])
                donorraw=(donor/"Courier.swift").read_text()
                self.assertIn('UIDocumentPickerViewController(forExporting: [source], asCopy: true)',donorraw)
                self.assertIn('E01HarborLong.txt',donorraw)
                self.assertIn(json.dumps((folder/"E01HarborLong.txt").read_text(),ensure_ascii=False),donorraw)
                self.assertEqual((donor/"project.yml").read_bytes(),(root/p.PROJECT).read_bytes())
                self.assertIn("E01_GEOMETRY", (root/p.UI).read_text())
                self.assertNotIn("UserDefaults",(root/p.UI).read_text())
                self.assertNotIn("launchEnvironment",(root/p.UI).read_text())
                bad=root/p.UI;raw=bad.read_bytes();bad.write_bytes(raw+b"\n")
                with self.assertRaises(RuntimeError):old.verify_prepared(root,ref,follow,g)
                bad.write_bytes(raw)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),37)
            finally:os.chdir(oldcwd)
if __name__=="__main__":unittest.main()
