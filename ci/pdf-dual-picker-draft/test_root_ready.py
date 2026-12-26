"""Exact committed-tree source preparation, adversarial semantic/gate fixtures."""
from pathlib import Path
import hashlib
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=Path.cwd()
sys.path.insert(0,str(HERE))
import root_ready as c

PATHS=("DuoReader","DuoReaderUITests","Config","ci/d09","ci/pdf-d09","ci/pdf-dual-d09","ci/pdf-sdk273",
       "ci/format-candidates","ci/epub-d09","ci/epub-return-controls","ci/phone_decode.swift",
       "ci/record_shelf76.py","ci/record_phone_layout.py","ci/start-ab","ci/receipt",str(c.SAVE),str(c.HELPER),
       "ci/d09_original_gate.py","ci/original_sample_table.py","ci/test_d09_original_gate.py")
def digest_tree(root):
    return {str(p.relative_to(root)):c.sha(p.read_bytes()) for p in root.rglob("*") if p.is_file()}

def run(*args,cwd=None):return sp.check_output(args,cwd=cwd)
def fixture_log(precompiled=False,binding=None):
    import json
    marks=["D09 PDF_PICKER_READY "+c.EXPERIMENT+" "+c.TEST_POST]
    if precompiled:marks+=["D09 DECODER_PREFLIGHT_BEGIN","D09 DECODER_PREFLIGHT_OK "+json.dumps(binding)]
    stages=[]
    for n in c.NAMES:stages.extend(["export-"+n,"save-root","save-"+n,"dual-export-"+n])
    for n in c.NAMES:stages.extend(["pick-"+n+"-root","pick-"+n+"-select","pick-"+n+"-returned","dual-import-"+n])
    for label in c.RETURNS:stages.extend(["dual-reader-gone-"+label,"AX_PDF begin return-"+label,
            "AX_PDF end return-"+label,"dual-shelf-ready-"+label,"dual-inventory-ready-"+label])
    stages.append("dual-a-reopened-original")
    marks.extend("D09 "+stage+" "+str(i+100.0) for i,stage in enumerate(stages))
    marks.extend(["D09 AX_PDF_APP_BEGIN 12","D09 AX_PDF_APP_END"])
    if precompiled:marks.append("D09 PREFLIGHT_DECODER_EXECUTED "+json.dumps(binding))
    return "\n".join(marks)+"\n"

class TestCandidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t=tempfile.TemporaryDirectory();cls.addClassCleanup(t.cleanup)
        cls.root=Path(t.name)
        # Git archive, not mutable shared worktree. Both original and
        # candidate derive from exactly the same committed formal source.
        raw=run("git","archive","HEAD","--",*PATHS,cwd=ROOT)
        sp.run(["tar","-xf","-","-C",str(cls.root)],input=raw,check=True)
        for cmd in (("ci/pdf-dual-d09/pdf_dual_d09.py","prepare"),
                    ("ci/epub-d09/epub_d09.py","capture-hevc"),
                    ("ci/pdf-dual-d09/observe_return.py","prepare")):
            run(sys.executable,"-I","-B",*cmd,cwd=cls.root)
        cls.pre=(cls.root/c.TEST).read_bytes()
        cls.before=digest_tree(cls.root)
        c.prepare(cls.root)
        cls.post=(cls.root/c.TEST).read_bytes()

    def test_exact_sole_test_change(self):
        self.assertEqual(c.sha(self.pre),c.TEST_PRE)
        self.assertEqual(c.sha(self.post),c.TEST_POST)
        self.assertEqual(self.post,c.transform_test(self.pre,self.root))
        after=digest_tree(self.root)
        self.assertEqual(set(after),set(self.before))
        self.assertEqual({p for p in after if after[p]!=self.before[p]},{str(c.TEST)})
        with self.assertRaises(RuntimeError):c.transform_test(self.pre+b"\n",self.root)
        with self.assertRaises(RuntimeError):c.transform_test(self.post,self.root)

    def test_all_native_reader_acceptance_preserved(self):
        before=self.pre.decode();after=self.post.decode()
        # Original UI/state assertions and all four snapshots untouched.
        tail='    private func page('
        self.assertEqual(before.split(tail,1)[1].replace('            root(donor, "save")','            guard saveRoot(donor, name) else { return }'),after.split(tail,1)[1])
        prefix='    private func atRoot('
        self.assertEqual(before.split(prefix,1)[0],after.split('    private let browseLabels',1)[0])
        for label in c.RETURNS:self.assertIn('closeToInventory("'+label+'")',after)
        for token in ('self.auditReturnAX(reader, "return-" + label)',
            'ready(item, stage + "-document", timeout: 60)','XCTAssertEqual(items.count, 1, "Duplicate file candidates")',
            'mark(stage + "-select")','item.tap()','returned.waitForExistence(timeout: 45)',
            'item.waitForNonExistence(timeout: 10)','XCTAssertFalse(document(donor, name).firstMatch.exists, "Refuse overwrite")',
            'tap(named(donor.buttons, ["Save", "存储", "保存"]), "save-" + name)'):
            self.assertIn(token,after)
        self.assertEqual(before.count(".coordinate("),after.count(".coordinate("))
        self.assertNotIn("private func atRoot(",after)

    def test_semantic_navigation_source_and_adversarial_table(self):
        s=c.READER_ROOT
        for token in ('!foreignNav && !locationHere && (localNav || localStatic)',
            'if localTitle && fileExists','guard items.count == 1','if actionable(item) && withinDeadline()',
            '(!foreignNav && !locationHere && fileExists)','otherNav && !browseNav && !localNav && !locationHere',
            'locationHere && !enteredLocation && actionable(location)',
            'locationHere && !localNav && !enteredLocation && actionable(locationButton)',
            'let hard = began + 225','ProcessInfo.processInfo.systemUptime < min(hard, deadline)',
            'element(boundBy:','["HarborMixed", "Harbor-text"].contains(name)'):
            if token=="element(boundBy:":self.assertNotIn(token,s)
            else:self.assertIn(token,s)
        # Source-linked decision model, not native Swift execution. It models
        # the exact ordered conjunctions above and tests both fixture names.
        def decision(*,local_nav=False,local_static=False,browse=False,other=False,
                     location=False,n=0,active=False,browsed=False,entered=False):
            foreign=browse or other
            title=not foreign and not location and (local_nav or local_static)
            if title and n>0:
                if n!=1:return "duplicate"
                if active:return "ready"
            if location and not entered:return "device"
            if other and not browse and not local_nav and not location and not browsed and not entered:return "browse"
            return "wait"
        for name in c.NAMES:
            with self.subTest(name=name):
                self.assertEqual(decision(local_nav=True,n=1,active=True),"ready")
                self.assertEqual(decision(local_static=True,n=1,active=True),"ready")
                self.assertEqual(decision(local_nav=True,n=0),"wait")
                self.assertEqual(decision(n=1,active=True),"wait") # title loading, no Browse
                self.assertEqual(decision(local_nav=True,n=1),"wait")
                self.assertEqual(decision(local_nav=True,n=2,active=True),"duplicate")
                self.assertEqual(decision(browse=True,local_static=True,location=True),"device")
                self.assertEqual(decision(browse=True,local_static=True,n=1,active=True),"wait")
                self.assertEqual(decision(other=True,local_static=True,n=1,active=True),"browse")
                self.assertEqual(decision(other=True,browsed=True),"wait")
                self.assertEqual(decision(location=True,entered=True),"wait")
                self.assertEqual(decision(browse=True,local_nav=True),"wait")

    def test_donor_save_separate_and_no_overwrite(self):
        s=c.donor_save(self.root)
        self.assertIn('private func saveRoot(_ host: XCUIApplication, _ name: String)',s)
        self.assertIn('named(host.staticTexts, empty).exists && !locationHere',s)
        self.assertIn('localTitle && active(save)',s)
        self.assertIn('guard !document(host, name).firstMatch.exists else',s)
        self.assertNotIn("readerRoot(",s)
        self.assertIn("browseLabels + otherRoots",s)

    def test_exact_runner_modes_and_mandatory_original(self):
        for pre in (False,True):
            raw=c.transform_runner((self.root/c.RUNNER).read_bytes(),self.root,pre)
            self.assertEqual(c.sha(raw),c.RUNNER_POST[pre])
            sp.run(["bash","-n"],input=raw,check=True)
            body=raw.decode()
            self.assertLess(body.index("observe_return.py prepare"),body.index(c.DRAFT+" prepare"))
            self.assertIn("observe_return.py collect || rc=1",body)
            self.assertIn("pdf_dual_d09.py validate-hevc",body)
            self.assertEqual(pre,c.DRAFT+" compile" in body)
            self.assertEqual(pre,c.DRAFT+" decode" in body)
            if pre:self.assertLess(body.index(c.DRAFT+" compile"),body.index("PHONE_UDID=$(python3"))
        self.assertEqual(c.CASE,"DuoReaderUITests/PDFDualRootTests/testTwoBooksRemainIndependent")
        # The strict original gate is part of run-disposable, after checked
        # native execution; no direct fixture gate or screenshot substitute.
        import inspect
        source=inspect.getsource(c.run_disposable)
        self.assertLess(source.index('"--hevc-return-ax"'),source.index('"ci/d09_original_gate.py"'))
        self.assertIn("stdout=log,stderr=sp.STDOUT,check=True",source)

    def test_log_order_and_distinct_snapshots(self):
        good=fixture_log();c.verify_marks(good)
        bad=(good.replace("pick-Harbor-text-root","pick-HarborMixed-root"),
             good.replace("AX_PDF end return-b ","AX_PDF end return-a "),
             good.replace("D09 AX_PDF_APP_END",""),
             good.replace("dual-a-reopened-original","dual-b-reopened-26"),
             good.replace("pick-Harbor-text-select","pick-Harbor-text-returned"))
        for log in bad:
            with self.assertRaises(RuntimeError):c.verify_marks(log)
        binding={"source_sha256":"a"*64,"binary_sha256":"b"*64,"toolchain_sha256":"c"*64}
        pre=fixture_log(True,binding);c.verify_marks(pre,True,binding)
        with self.assertRaises(RuntimeError):c.verify_marks(pre,True,dict(binding,binary_sha256="d"*64))
        with self.assertRaises(RuntimeError):c.verify_marks(pre.replace("D09 DECODER_PREFLIGHT_BEGIN",""),True,binding)

if __name__=="__main__":unittest.main()
