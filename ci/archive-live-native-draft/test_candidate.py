"""Synthetic state checks and exact local patch/source rendering, not native proof."""
import copy,json,plistlib,subprocess as sp,tempfile,unittest,uuid,sys
from pathlib import Path
import contract as c
import prepare_ui as p
REPO=Path(sys.argv.pop(1)).resolve()
class Offline(unittest.TestCase):
    def setUp(self):
        self.digest=c.sha(c.TXT);self.key="owned."+self.digest
        row=dict(id=self.digest,title="OrbitHarbor",file=self.digest+".txt",source=None,author="作者未标注",hints="...",group="inbox",manual=False)
        self.snapshots={};self.requests={};self.acks={}
        groups=[dict(id="inbox",name="待整理",words=[])]
        record=dict(page=1,paragraphCount=2,visited=[1],bookmarks=[],extracts=[dict(index=1,text=c.PARAS[1],terms=["灯塔"],capturedRevision="import-1:"+self.digest,dwellRevision="import-1:"+self.digest)])
        raw=json.dumps(record).encode();prefs=plistlib.dumps({self.key:raw,self.key+".paragraph":1})
        for i,stage in enumerate(c.STAGES):
            token=str(uuid.uuid4());self.requests[stage]=json.dumps(dict(name=stage,nonce=token,time=str(110+i),bookID=self.digest if i>=2 else "")).encode();self.acks[stage]=token.encode()
            cat=dict(groups=groups,automatic=True,volumes=[row],removed=[])
            if stage=="archived":cat.update(volumes=[],removed=[dict(book=row,position=0,batch=str(uuid.uuid4()))])
            self.snapshots[stage]=dict(catalog=json.dumps(cat).encode(),prefs=prefs if stage!="imported" else b"",originals={row["file"]:c.TXT})
        self.callbacks=[dict(bundle="com.jin.orbitcourier",event="export",file="OrbitHarbor.txt",digest=self.digest,time=101),
                        dict(bundle="com.jin.duoreader",event="select",file="OrbitHarbor.txt",digest="-",time=105)]
    def check(self):return c.verify_sequence(self.snapshots,self.requests,self.acks,self.callbacks,c.TXT,since=100)
    def rejects(self,msg):
        with self.assertRaisesRegex(ValueError,msg):self.check()
    def edit_cat(self,stage,fn):
        s=self.snapshots[stage];cat=json.loads(s["catalog"]);fn(cat);s["catalog"]=json.dumps(cat).encode()
    def edit_record(self,stage,fn):
        s=self.snapshots[stage];prefs=plistlib.loads(s["prefs"]);raw=prefs[self.key];r=json.loads(raw);fn(r);prefs[self.key]=json.dumps(r).encode();s["prefs"]=plistlib.dumps(prefs)
    def test_positive_synthetic_only(self):
        r=self.check();self.assertEqual(r["checkpoints"],5);self.assertEqual(r["visual"],"not-evaluated")
    def test_prefix_before_actual_ack(self):
        for n in range(1,6):
            snaps={s:self.snapshots[s] for s in c.STAGES[:n]};reqs={s:self.requests[s] for s in c.STAGES[:n]}
            self.assertEqual(c.verify_prefix(snaps,reqs,self.callbacks,c.TXT,since=100)["stages"],n)
    def test_same_length_changed_original(self):
        s=self.snapshots["archived"]["originals"];k=next(iter(s));s[k]=b"X"+s[k][1:];self.rejects("original missing/changed")
    def test_missing_original(self):
        self.snapshots["restored"]["originals"]={};self.rejects("original missing")
    def test_duplicate_history(self):
        self.edit_cat("archived",lambda m:m["removed"].append(m["removed"][0]));self.rejects("one archived row")
    def test_wrong_restore_row(self):
        self.edit_cat("restored",lambda m:m["volumes"][0].update(group="other"));self.rejects("changed exact book metadata")
    def test_changed_raw_record_same_semantic(self):
        self.edit_record("restored",lambda r:None)
        s=self.snapshots["restored"];prefs=plistlib.loads(s["prefs"]);prefs[self.key]=b" "+prefs[self.key];s["prefs"]=plistlib.dumps(prefs)
        self.rejects("serialized reading record")
    def test_wrong_anchor(self):
        self.edit_record("reopened",lambda r:r.update(page=0));self.rejects("semantic anchor")
    def test_stale_revision(self):
        self.edit_record("baseline",lambda r:r["extracts"][0].update(dwellRevision="old"));self.rejects("revision-bound dwell")
    def test_changed_note(self):
        self.edit_record("archived",lambda r:r.update(annotations={"1":{"text":"different"}}));self.rejects("seeded/private note")
    def test_wrong_reopened_semantic_record(self):
        self.edit_record("reopened",lambda r:r.update(bookmarks=[1]));self.rejects("changed prior semantic")
    def test_dynamic_id_mismatch(self):
        r=json.loads(self.requests["archived"]);r["bookID"]="0"*64;self.requests["archived"]=json.dumps(r).encode();self.rejects("identity mismatch")
    def test_wrong_callback(self):
        self.callbacks[1]["bundle"]="other";self.rejects("callback identity")
    def test_duplicate_callback(self):
        self.callbacks.append(self.callbacks[-1]);self.rejects("duplicate actual")
    def test_missing_ack(self):
        self.acks.pop("restored");self.rejects("incomplete actual")
    def test_duplicate_nonce(self):
        old=json.loads(self.requests["archived"]);r=json.loads(self.requests["restored"]);r["nonce"]=old["nonce"];self.requests["restored"]=json.dumps(r).encode();self.rejects("duplicate nonce")
    def test_exact_render_no_seed_or_old_search_note(self):
        rendered=p.render(REPO);source=rendered["DuoReaderUITests/ArchiveLiveRestoreTests.swift"].decode()
        self.assertEqual({name:p.sha(raw) for name,raw in rendered.items()},p.RENDER_POST)
        for x in ("launchArguments","-shelfCycleTest","-passageUI","import-fixture","coordinate(withNormalizedOffset","note-save","D09NoSuchPhrase","UserDefaults"):
            self.assertNotIn(x,source)
        for x in ("batch-item-","restore-","passage-read","owned-ink-1","checkpoint(\"archived\", id)","normal-reopen"):
            self.assertIn(x,source)
    def test_actual_two_patch_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo=Path(tmp)/"clone"
            sp.run(["git","clone","-q","--shared",str(REPO),str(repo)],check=True)
            sp.run(["git","-C",str(repo),"checkout","-q","--detach",p.BASE],check=True)
            for patch in ("ci/archive-transaction-draft/archive-transaction.patch","ci/archive-transaction-followup-draft/archive-recovery-followup.patch"):
                sp.run(["git","-C",str(repo),"apply","--check","--whitespace=error",str(REPO/patch)],check=True)
                sp.run(["git","-C",str(repo),"apply","--whitespace=error",str(REPO/patch)],check=True)
            p.verify_candidate(repo)
            (repo/"DuoReader/LibraryView.swift").write_text("drift")
            with self.assertRaises(ValueError):p.verify_candidate(repo)
if __name__=="__main__":unittest.main()
