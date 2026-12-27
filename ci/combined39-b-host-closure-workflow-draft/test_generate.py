"""Actual exact latest parent and bounded shallow source preflight; no hosted run."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cwd=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        os.chdir(cls.repo);cls.git("config","user.name","Offline combined39");cls.git("config","user.email","offline@example.invalid")
    @classmethod
    def tearDownClass(cls):os.chdir(cls.cwd);cls.tmp.cleanup()
    @classmethod
    def git(cls,*args,data=None):
        return sp.check_output(["git","-C",str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
    def commit(self,parent,files,message):
        self.git("read-tree",parent)
        for path,raw,mode in files:
            oid=self.git("hash-object","-w","--stdin",data=raw);self.git("update-index","--add","--cacheinfo",f"{mode},{oid},{path}")
        return self.git("commit-tree",self.git("write-tree"),"-p",parent,"-m",message)
    def activate(self,raw=None,extra=(),message=g.MESSAGE,mode="100644"):
        data=g.render(PARENT)[0].encode() if raw is None else raw
        return self.commit(PARENT,[(g.NEW,data,mode),*extra],message)
    def test_exact_scope_and_no_old_host_rerun(self):
        raw,pins,values=g.render(PARENT);g.verify(PARENT,self.activate())
        self.assertEqual(len(pins),169);self.assertIn(g.TEMPLATE,pins);self.assertNotIn(g.NEW,pins)
        self.assertTrue({g.FREEZE,g.ACTUAL,*(x[0] for x in g.PACKAGES.values())}<=set(values));self.assertLessEqual(max(values.values())+2,512)
        obj=yaml.safe_load(raw);job=obj["jobs"]["compile"];steps=job["steps"];run=steps[0]["run"]
        self.assertEqual(obj["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertIn(PARENT,job["if"]);self.assertIn(g.MESSAGE,job["if"]);self.assertIn("github.run_attempt == '1'",job["if"])
        self.assertEqual(obj["permissions"],{});self.assertEqual(obj["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        self.assertEqual(job["runs-on"],"xcode-27");self.assertEqual(job["timeout-minutes"],150)
        self.assertIn("--depth=512",run);self.assertIn("COMBINED39_D01_E01_E04_E05_SOURCE_REGRESSIONS_OK",run)
        self.assertIn(g.CLOSURE+"/run.py group39-b compile --ref",run);self.assertNotIn(g.DIR+"/run.py compile --ref",run);self.assertNotIn(g.OLD+"/run.py compile --ref",run)
        self.assertEqual(g.HOSTS,("D01","E01","E04","E05"));self.assertEqual(len(set(g.HOST_MARKERS)),4);self.assertTrue(all(m in run for m in g.HOST_MARKERS));self.assertTrue(all("COMBINED39_D01_E01_E04_E05_NEW_HOST "+h+" PASS" in run for h in g.HOSTS));self.assertIn("COMBINED39_D01_E01_E04_E05_EXACT_INPUTS",run);self.assertIn("COMBINED39_D01_E01_E04_E05_STRICT_APP PASS",run);self.assertIn(g.MARKER,run);self.assertIn(g.OUTER_MARKER,run);self.assertIn(g.BOUND,run);self.assertIn(g.CLOSURE_PASS,run);self.assertIn(g.CLOSURE_CHECK,run);self.assertIn(g.CLOSURE_PREP,run);self.assertEqual(run.count(g.CLOSURE+"/run.py group39-b compile --ref"),1);self.assertEqual(run.count("python3 -B "+g.CLOSURE+"/test_run.py"),1);self.assertNotIn(".github/workflows/duo-combined39-d01-e01-e04-e05-strict-compile.yml",raw)
        self.assertIn("PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS",run)
        self.assertNotIn("COMBINED_HOST_FIXTURE",raw);self.assertNotIn("test-without-building",raw);self.assertNotIn("workflow_dispatch",raw)
        self.assertIn("exec >/dev/null 2>&1",run);self.assertIn("age --encrypt --recipient",run)
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/combined39-b-host-closure-v2-transfer/diagnostics.age")
        self.assertEqual(steps[1]["with"]["retention-days"],1);self.assertIn('test ! -e "$RUNNER_TEMP/combined39-b-host-closure-v2-failed"',steps[2]["run"])
        sp.run(["bash","-n"],input=run,text=True,check=True)
    def test_exact_child_and_pin_negatives(self):
        raw=g.render(PARENT)[0]
        for kw in ({"message":"wrong"},{"mode":"100755"},{"extra":[("extra.md",b"x","100644")]},{"raw":raw.replace("--depth=512","--depth=64").encode()}):
            with self.assertRaises(RuntimeError):g.verify(PARENT,self.activate(**kw))
        for path in list(g.PINS)+["ci/strict-swift-filelist-draft/filelist.py","ci/epub-chapter-provenance-v2-draft/make_fixtures.py","DuoReader/PersonalShelf.swift",next(iter(g.PACKAGES))+"/extra.swift",g.DIR+"/extra.py"]:
            with self.subTest(path=path),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(path,b"drift","100644")],"drift"))
        with self.assertRaises(RuntimeError):g.render(self.activate())
    def test_old_success_cannot_replace_dependency_closed_success(self):
        run=yaml.safe_load(g.render(PARENT)[0])["jobs"]["compile"]["steps"][0]["run"]
        start=f"if [[ \"$(grep -xc '{g.MARKER}' ../compile.log)\" != 1 ]]; then result=fail; fi"
        self.assertEqual(run.count(start),1)
        gates=run[run.index(start):run.index("phase=DIAGNOSTICS_ENCRYPT")]
        old=[g.MARKER,*g.HOST_MARKERS,
             *["COMBINED39_D01_E01_E04_E05_NEW_HOST "+h+" PASS" for h in g.HOSTS],
             "COMBINED39_D01_E01_E04_E05_STRICT_APP PASS","COMBINED39_D01_E01_E04_E05_EXACT_INPUTS {}",
             "STRICT_SWIFT_FILELIST_EXACT_RECORDS OK {}"]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);work=t/"run";work.mkdir()
            for rows,wanted in ((old,"fail"),(old+[g.BOUND],"fail"),(old+[g.CLOSURE_PASS],"fail"),
                    (old+[g.BOUND,g.CLOSURE_PASS],"pass"),(old+[g.BOUND,g.BOUND,g.CLOSURE_PASS],"fail"),
                    (old+[g.BOUND,g.CLOSURE_PASS,g.CLOSURE_PASS],"fail"),
                    (old+[g.BOUND.replace(g.LAYOUT_SHA,"0"*64),g.CLOSURE_PASS],"fail")):
                (t/"compile.log").write_text("\n".join(rows)+"\n")
                actual=sp.check_output(["bash","-c","result=pass\n"+gates+'\nprintf "%s" "$result"'],cwd=work,text=True)
                self.assertEqual(actual,wanted)
    def test_actual_shallow_pretoolchain(self):
        head=self.activate();self.git("update-ref","refs/heads/offline-combined39",head)
        run=yaml.safe_load(g.render(PARENT)[0])["jobs"]["compile"]["steps"][0]["run"]
        script=run.split("phase=ENCRYPTOR",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        self.assertIn("--depth=512",script)
        for bad in (False,True):
            with tempfile.TemporaryDirectory() as temp:
                env=dict(os.environ,RUNNER_TEMP=temp,GITHUB_SHA=head);env.pop("RUNNER_DEBUG",None)
                value=sp.run(["bash","-c",script.replace("--depth=512","--depth=64") if bad else script],env=env,capture_output=True,text=True,timeout=750)
                if bad:
                    self.assertNotEqual(value.returncode,0);self.assertNotIn("COMBINED39_D01_E01_E04_E05_SOURCE_ONLY_OK",value.stdout);self.assertNotIn(g.CLOSURE_PREP,value.stdout)
                else:
                    self.assertEqual(value.returncode,0,value.stdout+value.stderr)
                    self.assertIn("COMBINED39_B_HOST_CLOSURE_V2_SOURCE_AND_RUNNER_REGRESSIONS OK",value.stdout)
                    self.assertIn("COMBINED39_D01_E01_E04_E05_SOURCE_REGRESSIONS_OK",value.stdout)
                    self.assertIn("COMBINED39_D01_E01_E04_E05_SOURCE_ONLY_OK",value.stdout);self.assertIn(g.CLOSURE_CHECK,value.stdout);self.assertIn(g.CLOSURE_PREP,value.stdout)
if __name__=="__main__":unittest.main()
