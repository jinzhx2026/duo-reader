"""Synthetic-only offline negatives; no native execution or receipt."""
import hashlib,json,plistlib,tempfile,time,unittest,sys,uuid
from pathlib import Path
from unittest.mock import patch
import host
import observer
REPO=Path(sys.argv.pop(1)).resolve()
class Offline(unittest.TestCase):
    def setUp(self):
        self.s=host.State(REPO); self.start=time.time()-10
        self.specs=self.s.specs
        self.callbacks=[]
    def snapshot(self,stage):
        if stage.endswith("-export-confirmed"):return None
        n=1 if stage=="txt-import-returned" else 2
        if stage.endswith("-import-returned"):anchors=None
        elif stage=="txt-target-dwell":anchors=(1,0)
        elif stage=="epub-target-dwell":anchors=(0,8)
        else:anchors=host.ANCHORS[self.s.contract.STAGES.index(stage)]
        rows=[]; originals={}; prefs={}
        for i,(raw,title,ext,paras) in enumerate(self.specs[:n]):
            d=host.sha(raw); f=d+ext; k="owned."+d; rev="import-1:"+d; target=self.s.contract.TARGET[i]
            rows.append(dict(id=d,title=title,file=f,source=None)); originals[f]=raw
            if anchors is not None:
                p=anchors[i]; prefs[k+".paragraph"]=p
                prefs[k]=json.dumps(dict(page=p,paragraphCount=len(paras),visited=[target],
                    extracts=[dict(index=target,text=paras[target],capturedRevision=rev,dwellRevision=rev)])).encode()
        return json.dumps(dict(volumes=rows,removed=[])).encode(),plistlib.dumps(prefs),originals
    def event_rows(self,stage):
        plan=self.s.callback_plan(stage)
        return [dict(bundle=b,event=e,file=f,digest=d,time=self.start+i+1) for i,(b,e,f,d) in enumerate(plan)]
    def accept(self,stage):
        snap=self.snapshot(stage); rows=self.event_rows(stage)
        plan,rec=self.s.validate(stage,rows,snap,self.start,self.start+9)
        self.s.commit(stage,snap,plan,rec)
    def advance(self,stage):
        for s in host.STAGES:
            if s==stage:return
            self.accept(s)
    def test_full_sequence_synthetic_only(self):
        for s in host.STAGES:self.accept(s)
        self.assertEqual(self.s.step,13)
    def test_missing_callback(self):
        with self.assertRaises(ValueError):self.s.validate(host.STAGES[0],[],None,self.start,self.start+9)
    def test_repeated_callback(self):
        stage=host.STAGES[0]; rows=self.event_rows(stage);rows.append(rows[-1])
        with self.assertRaises(ValueError):self.s.validate(stage,rows,None,self.start,self.start+9)
    def test_wrong_process(self):
        stage=host.STAGES[0]; rows=self.event_rows(stage);rows[0]["bundle"]=host.BUNDLE
        with self.assertRaises(ValueError):self.s.validate(stage,rows,None,self.start,self.start+9)
    def test_stale_callback(self):
        stage=host.STAGES[0];rows=self.event_rows(stage); rows[0]["time"]=self.start-1
        with self.assertRaises(ValueError):self.s.validate(stage,rows,None,self.start,self.start+9)
    def test_wrong_digest(self):
        stage=host.STAGES[0];rows=self.event_rows(stage);rows[1]["digest"]="0"*64
        with self.assertRaises(ValueError):self.s.validate(stage,rows,None,self.start,self.start+9)
    def test_out_of_order(self):
        with self.assertRaises(ValueError):self.s.validate(host.STAGES[1],[],None,self.start,self.start+9)
    def test_wrong_import_bytes(self):
        stage="txt-import-returned";self.advance(stage);cat,p,f=self.snapshot(stage)
        key=next(iter(f));f[key]=b"X"+f[key][1:]
        with self.assertRaises(ValueError):self.s.validate(stage,self.event_rows(stage),(cat,p,f),self.start,self.start+9)
    def test_preexisting_record(self):
        stage="epub-import-returned";self.advance(stage);cat,p,f=self.snapshot(stage)
        with self.assertRaises(ValueError):self.s.validate(stage,self.event_rows(stage),(cat,plistlib.dumps({"owned.x":b"data"}),f),self.start,self.start+9)
    def test_invalid_dwell(self):
        stage="txt-target-dwell";self.advance(stage);cat,p,f=self.snapshot(stage)
        p=plistlib.loads(p);k=next(k for k in p if k.endswith(".paragraph"))
        p[k]=0
        with self.assertRaises(ValueError):self.s.validate(stage,self.event_rows(stage),(cat,plistlib.dumps(p),f),self.start,self.start+9)
    def test_readonly_mutation(self):
        stage="child_focus";self.advance(stage);cat,p,f=self.snapshot(stage)
        p=plistlib.loads(p);k=next(k for k in p if not k.endswith(".paragraph"))
        r=json.loads(p[k]);r["bookmarks"]=[0];p[k]=json.dumps(r).encode()
        with self.assertRaises(ValueError):self.s.validate(stage,self.event_rows(stage),(cat,plistlib.dumps(p),f),self.start,self.start+9)
    def test_request_invalid_stale_duplicate(self):
        now=time.time(); nonce=str(uuid.uuid4())
        row=dict(name=host.STAGES[0],nonce=nonce,time=str(now))
        raw=lambda x:json.dumps(x).encode()
        self.assertEqual(host.parse_request(raw(row),row["name"],now-10,now,now,set())[0],nonce)
        for invalid,seen,mtime in [(dict(row,time=str(now-100)),set(),now-100),(row,{nonce.upper()},now),
                                  (dict(row,name="other"),set(),now),(row,set(),now-100)]:
            with self.assertRaises(ValueError):host.parse_request(raw(invalid),row["name"],now-10,now,mtime,seen)
        with self.assertRaises(ValueError):host.parse_request(raw(row)[:-1]+b',"name":"x"}',row["name"],now-10,now,now,set())
    def test_symlink_evidence_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve(); actual=root/"actual"; actual.write_bytes(b"x")
            link=root/"link";link.symlink_to(actual)
            with self.assertRaises(ValueError):host.safe(link,10,root)
    def test_actual_ack_protocol_on_synthetic_temp_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve(); folder=root/"Documents"/("knowledge-two-files-"+str(uuid.uuid4()))
            folder.mkdir(parents=True)
            stage=host.STAGES[0]; nonce=str(uuid.uuid4()); now=time.time()
            p=folder/(stage+".request")
            p.write_text(json.dumps(dict(name=stage,nonce=nonce,time=str(now))))
            rows=self.event_rows(stage)
            class Adapter:
                since=self.start
                def runner(inner):return root
                def snapshot(inner,stage):return None
                def callbacks(inner):return rows
            h=host.Host(Adapter(),self.s)
            request=h.inspect(stage); plan,record=self.s.validate(stage,rows,None,self.start,request[3])
            rows[0]["digest"]="wrong"
            with self.assertRaises(ValueError):h.acknowledge(stage,request,None,plan,record)
            self.assertFalse((folder/(stage+".ack")).exists())
            self.assertEqual(self.s.step,0)
            rows[:]=self.event_rows(stage)
            h.acknowledge(stage,request,None,plan,record)
            self.assertEqual((folder/(stage+".ack")).read_text(),nonce)
            self.assertEqual(self.s.step,1)
            (folder/(host.STAGES[1]+".ack")).write_text("stale")
            with self.assertRaises(ValueError):h.inspect(host.STAGES[1])
    def test_new_callback_cannot_predate_prior_request(self):
        stage=host.STAGES[0]; rows=self.event_rows(stage)
        plan,rec=self.s.validate(stage,rows,None,self.start,self.start+9)
        self.s.commit(stage,None,plan,rec,self.start+9)
        nxt=host.STAGES[1]
        with self.assertRaises(ValueError):
            self.s.validate(nxt,self.event_rows(nxt),None,self.start,self.start+10)
    def test_observer_pinned_no_source_mutation(self):
        rows=observer.render(REPO)
        for name,raw in rows.items():
            self.assertIn(b'com.jin.knowledge.probe',raw)
            self.assertNotIn(b'UserDefaults.standard.set',raw.split(b'Passive diagnostic')[-1].split(b'resolve(urls)',1)[0] if name.startswith("DuoReader") else raw)
        self.assertIn(b'let actual = try? Data(contentsOf: url)',rows["txt/Courier.swift"])
        with patch.dict(observer.PINS,{"DuoReader/PersonalShelf.swift":"0"*64}):
            with self.assertRaises(ValueError):observer.render(REPO)
if __name__=="__main__":unittest.main()
