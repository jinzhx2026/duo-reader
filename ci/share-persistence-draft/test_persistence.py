from pathlib import Path
import hashlib,json,os,subprocess as sp,tempfile,unittest
from unittest.mock import patch
import persistence as p
import matrix as m

def snapshot(pid,identifier="public.plain-text"):
    return {"core":{k:True for k in p.CORE},"type":identifier,"pids":pid}
def receipts():
    return {"first":snapshot([101]),"stopped":snapshot([]),"reopened":snapshot([102])}

def synthetic_logs(route):
    marks=list(m.marks(route,"txt"));marks.insert(1,"save-root")
    marks+=["before-restart","reader-terminated","second-launch","second-enter","second-inventory","second-collected","second-read","second-original-text","second-listen-enabled","after-restart","source-check-start","source-check-root","source-check-select","source-bytes-confirmed"]
    rows=["PERSIST_EXPERIMENT "+p.EXPERIMENT+" "+route+" "+p.TEST_SHA+" "+p.OBSERVERS[route][1],"SHARE_ROUTE_HOST_MATRIX_OK","SHARE_ROUTE_GENERATED_BUNDLES_OK"]
    pre={"initial_group_empty":True} if route=="open" else {"one_staged":True,"bytes_match":True,"typed_provider":True,"identifier":"public.plain-text"}
    phase={"before-restart":"first","reader-terminated":"stopped","after-restart":"reopened"}
    for mark in marks:
        if mark==("enter" if route=="share" else "open-files-root"):
            rows+=["PERSIST_COLD "+route+" no-reader-process","MATRIX_PRE "+route+" txt "+json.dumps(pre)]
        rows.append("D09 "+mark+" 101.0")
        if mark in phase:
            stage=phase[mark]
            rows.append("PERSIST_CHECK "+stage+" "+json.dumps(receipts()[stage]))
    rows.append("PERSIST_FINAL "+route+" public.plain-text")
    return "\n".join(rows)+"\n"

class TestPersistence(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.data=self.base/"data"
        self.root=self.data/"Library/Application Support/Collection";self.root.mkdir(parents=True)
        (self.data/"tmp").mkdir()
        self.group=self.base/"group";self.group.mkdir()
        self.archive=self.root/(p.SPEC.digest+".txt")
        self.archive.write_bytes(m.fixture("txt"))
        self.row=dict(id=p.SPEC.digest,title=p.SPEC.title,author=p.SPEC.author,file=self.archive.name,source=None,manual=False)
        (self.root/"index.json").write_text(json.dumps({"volumes":[self.row]}))
    def test_exact_target_and_no_bypass(self):
        p.verify_inputs()
        original=(p.CI/"share-route-draft/NativeShareTests.swift").read_text()
        generated=p.rewrite_test(original)
        self.assertEqual(hashlib.sha256(generated.encode()).hexdigest(),p.TEST_SHA)
        self.assertIn(p.proven_reader_root(),generated)
        self.assertNotIn("private func atRoot",generated)
        self.assertEqual(generated.count('guard saveRoot(donor) else { return }'),2)
        self.assertEqual(generated.count('reader.terminate()'),2)
        self.assertEqual(generated.count('verifyOriginalSource(donor)'),2)
        self.assertEqual(generated.count('try signal("02-import", "before-restart")'),2)
        self.assertIn('testFilesShareTXTAndRead',generated)
        self.assertIn('testFilesOpenTXTAndRead',generated)
        self.assertEqual(generated.count('tap(donor.buttons["courier-export"], "export")'),2)
        self.assertEqual(generated.count('tap(donor.buttons["courier-check"], "source-check-start")'),1)
        with self.assertRaises(RuntimeError):p.rewrite_test(original+"\n")
        with self.assertRaises(RuntimeError):p.rewrite_test(original.replace("testFilesShareTXTAndRead","wrongCase"))
    def test_both_positive_logs_and_checkpoint_shape(self):
        self.assertEqual(p.verified_checkpoints(receipts()),"public.plain-text")
        for route in ("share","open"):p.validate_logs(route,synthetic_logs(route))
    def test_no_relabelled_or_missing_or_out_of_order_evidence(self):
        log=synthetic_logs("share")
        for old,new in (("PERSIST_EXPERIMENT","OTHER_EXPERIMENT"),(p.TEST_SHA,"a"*64),("D09 source-bytes-confirmed ","D09 archived-only "),("D09 second-launch ","D09 background-resume "),("PERSIST_COLD share no-reader-process","PERSIST_COLD share unknown"),("PERSIST_CHECK stopped ","PERSIST_CHECK wrong "),("D09 after-restart ","D09 before-restart ")):
            with self.subTest(old=old),self.assertRaises(RuntimeError):p.validate_logs("share",log.replace(old,new,1))
        with self.assertRaises(RuntimeError):p.validate_logs("open",log)
        with self.assertRaises(RuntimeError):p.validate_logs("share",log+"D09 source-bytes-confirmed 999\n")
    def test_fail_no_true_process_restart(self):
        for stage,ids in (("first",[]),("first",[101,109]),("stopped",[101]),("reopened",[101]),("reopened",[]),("reopened",[True])):
            bad=receipts();bad[stage]["pids"]=ids
            with self.subTest(stage=stage,ids=ids),self.assertRaises(RuntimeError):p.verified_checkpoints(bad)
        bad=receipts();bad["reopened"]["type"]="public.utf8-plain-text"
        with self.assertRaises(RuntimeError):p.verified_checkpoints(bad)
        bad=receipts();bad["stopped"]["core"]["archive_bytes"]=False
        with self.assertRaises(RuntimeError):p.verified_checkpoints(bad)
    def test_open_durable_callback_not_replayed_and_no_duplicate(self):
        marker=self.data/p.DURABLE
        marker.write_text("public.plain-text")
        pre={"initial_group_empty":True}
        self.assertEqual(p.storage("open",self.data,self.group,pre)["type"],"public.plain-text")
        marker.write_text("invalid")
        with self.assertRaises(RuntimeError):p.storage("open",self.data,self.group,pre)
        marker.write_text("public.plain-text")
        (self.root/("b"*64+".txt")).write_bytes(b"duplicate")
        with self.assertRaises(RuntimeError):p.storage("open",self.data,self.group,pre)
    def test_share_type_and_opposite_callback_rejection(self):
        marker=self.group/m.TYPE_MARK;marker.write_text("public.plain-text")
        pre={"one_staged":True,"bytes_match":True,"typed_provider":True,"identifier":"public.plain-text"}
        self.assertEqual(p.storage("share",self.data,self.group,pre)["type"],"public.plain-text")
        (self.data/p.DURABLE).write_text("public.plain-text")
        with self.assertRaises(RuntimeError):p.storage("share",self.data,self.group,pre)
        (self.data/p.DURABLE).unlink()
        marker.write_text("public.utf8-plain-text")
        with self.assertRaises(RuntimeError):p.storage("share",self.data,self.group,pre)
    def test_final_contract_literal_storage_and_source(self):
        result={k:True for k in p.CORE|{"native_type","first_storage","stopped_storage","second_storage","distinct_processes","source_original"}}
        p.contract(result)
        for bad in (dict(result,source_original=False),dict(result,second_storage=1),dict(result,extra=True)):
            with self.assertRaises(RuntimeError):p.contract(bad)
    def test_actual_ack_files_only_after_validated_snapshots(self):
        import record_phone_layout as phone
        import record_shelf76 as recorder
        directory=self.base/"signals";directory.mkdir()
        out=self.base/"out";out.mkdir()
        (self.data/p.DURABLE).write_text("public.plain-text")
        for i,phase in enumerate(p.PHASES+("end",),101):
            (directory/("02-import."+phase)).write_text(str(i))
        requested=[]
        def wait(test,folder,pattern,since):
            requested.append(pattern)
            return directory/pattern
        def clip(name,*args):
            self.assertEqual(recorder.wait_for(None,directory,"02-import.end",100),directory/"02-import.end")
        def record(bundle):
            phone.clip("02-import")
        def container(kind):return self.group if kind==p.smoke.GROUP else self.data
        with patch.object(p,"OUT",out),patch.object(p,"bounded_container",side_effect=container),patch.object(p,"pids",side_effect=[[],[101],[],[102]]),patch.object(recorder,"wait_for",side_effect=wait),patch.object(phone,"clip",side_effect=clip),patch.object(p.d09,"record",side_effect=record):
            p.record("open","offline-only")
        self.assertEqual(requested,["02-import."+x for x in p.PHASES+("end",)])
        for phase in p.PHASES:self.assertTrue((directory/("02-import."+phase+".ack")).exists())
        self.assertEqual(p.verified_checkpoints(json.loads((out/"persistence-checkpoints.json").read_text())),"public.plain-text")
        # Real marker/ack function again: failed second checkpoint cannot ack
        # or proceed to second launch, even if an end marker already exists.
        for marker in directory.glob("*.ack"):marker.unlink()
        with patch.object(p,"OUT",out),patch.object(p,"bounded_container",side_effect=container),patch.object(p,"pids",return_value=[]),patch.object(p,"checkpoint",side_effect=[snapshot([101]),RuntimeError("invalid")]),patch.object(recorder,"wait_for",side_effect=wait),patch.object(phone,"clip",side_effect=clip),patch.object(p.d09,"record",side_effect=record):
            with self.assertRaises(RuntimeError):p.record("open","offline-only")
        self.assertTrue((directory/"02-import.before-restart.ack").exists())
        self.assertFalse((directory/"02-import.terminated.ack").exists())
        self.assertFalse((directory/"02-import.after-restart.ack").exists())
    def test_original_sample_gate_failure_is_not_native_pass(self):
        wrapper=p.CI/"share-persistence-draft/run_persistence.sh"
        for native_rc,gate_rc,expected,invokes in ((0,0,0,True),(0,1,1,True),(1,0,1,False)):
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp);(path/"citation-proof").mkdir()
                log=path/"citation-proof/run.log";log.write_text("offline original log\n")
                stub=path/"python3"
                stub.write_text('#!/bin/sh\ncase "$*" in\n *"emit-run") echo "exit '+str(native_rc)+'";;\n *"d09_original_gate.py --case DuoReaderUITests/NativeShareTests/testFilesShareTXTAndRead") echo OFFLINE-ORIGINAL-LEDGER-STUB; exit '+str(gate_rc)+';;\n *) exit 99;;\nesac\n')
                stub.chmod(0o700)
                result=sp.run(["bash",str(wrapper),"share"],cwd=path,env=dict(os.environ,PATH=tmp+":"+os.environ["PATH"]),capture_output=True,text=True)
                self.assertEqual(result.returncode,expected,result.stderr)
                self.assertEqual("OFFLINE-ORIGINAL-LEDGER-STUB" in log.read_text(),invokes)

if __name__=="__main__":unittest.main()
