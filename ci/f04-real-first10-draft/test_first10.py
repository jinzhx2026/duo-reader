"""Real source rendering and synthetic admission controls only; no native/UI/receipt."""
import json,os,plistlib,subprocess as sp,sys,tempfile,time,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import admission as a,overlay as o,probe,plan
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.n,cls.fs,cls.t,cls.c=a.load(REPO)
 def test_exact_actual_source_overlay(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)/'base'
   raw=sp.check_output([sys.executable,'-B',str(REPO/'ci/f04-real-late-endpoint-draft/prepare.py'),'--repo',str(REPO),'--out',str(root)],cwd=REPO,timeout=180)
   before=json.loads(raw);report=o.apply(REPO,root,before)
   self.assertEqual(report['privateProductMap'],o.POST_MAP);self.assertEqual(report['changed'],o.POST)
   self.assertEqual({k for k in report['files'] if report['files'][k]!=before['files'][k]},set(o.POST))
   self.assertFalse(report['actualNativeTest']);self.assertEqual(report['files']['product/DuoReader/CitationReview.swift'],before['files']['product/DuoReader/CitationReview.swift'])
   text=(root/o.SHELF).read_text()
   self.assertLess(text.index('F04FilesTrace.event("import"'),text.index('resolve(urls)'))
   body=text.split('let f04WasVerified',1)[1];self.assertLess(body.index('source.capture('),body.index('reading.save('));self.assertLess(body.index('reading.save('),body.index('F04FilesTrace.event("dwell"'))
   self.assertIn('dwellRevision == sourceRevisionForF04',body);self.assertIn('UserDefaults.standard.data(forKey: volume.storageKey)',body)
   for role in ('A','B','C'):
    donor=(root/'donors'/role/'Courier.swift').read_text()
    self.assertIn('UIDocumentPickerViewController(forExporting: [source], asCopy: true)',donor)
    self.assertIn('let actual = try? Data(contentsOf: url)',donor);self.assertIn('F04FilesTrace.digest(actual)',donor)
    self.assertNotIn('write(to: url, options: .atomic)\n                    F04FilesTrace',donor)
   route=(root/o.ROUTE).read_text();self.assertIn('donor.launchEnvironment["F04_LATE_TOKEN"] = token',route)
   self.assertEqual(route.count('F04_LATE_TOKEN'),2);self.assertNotIn('UserDefaults',route)
   with self.assertRaises(ValueError):o.apply(REPO,root,before) # changed base cannot be applied twice
 def test_callback_exact_identity_and_time(self):
  c=self.c;token=str(uuid.uuid4()).upper();now=time.time()
  spec=a.PLAN[0][1];body=dict(schema=a.SCHEMA,token=token,bundle=spec[0],pid='123',epoch=str(now),event=spec[1],file=spec[2],digest=c.sha(c.RAW[2]),key='-',paragraph='-',recordSHA256='-')
  raw=json.dumps(body).encode();self.assertEqual(a.callback(raw,spec,token,now-1,now,now,c)[0],body)
  for change in ({'token':str(uuid.uuid4()).upper()},{'pid':'０１'},{'file':'F04Fruit.txt'},{'digest':'a'*64},{'bundle':'other'},{'event':'export'},{'epoch':str(now-50)},{'key':c.KEYS[2]}):
   with self.assertRaises(ValueError):a.callback(json.dumps({**body,**change}).encode(),spec,token,now-1,now,now,c)
  with self.assertRaises(ValueError):a.callback(raw,spec,token,now-1,now-5,now,c)
  spec=a.PLAN[8][0];body.update(bundle=spec[0],event=spec[1],file=spec[2],paragraph=spec[3],digest=c.sha(c.RAW[1]),key=c.KEYS[1],recordSHA256='a'*64)
  # Real dwell may happen after actual runner request, but Files callback may not.
  self.assertEqual(a.callback(json.dumps(body).encode(),spec,token,now-10,now-3,now,c)[0],body)
 def fixture(self,root):
  data=root/'data';(data/'Library/Application Support/Collection').mkdir(parents=True);(data/'Library/Preferences').mkdir(parents=True);(data/'Documents').mkdir()
  return self.fs.Tree(data)
 def test_three_real_fixture_shapes_and_four_dwell_gates(self):
  c=self.c
  with tempfile.TemporaryDirectory() as tmp:
   tree=self.fixture(Path(tmp).resolve());col=tree.path/'Library/Application Support/Collection';pref=tree.path/'Library/Preferences'/(a.APP+'.plist')
   catalog=[];records={}
   try:
    for step,i in ((3,2),(4,1),(5,0)):
     k=c.KEYS[i];catalog.insert(0,dict(id=k[6:],title=c.ROWS[i][1],file=k[6:]+'.txt',source=None));(col/(k[6:]+'.txt')).write_bytes(c.RAW[i]);(col/'index.json').write_bytes(json.dumps(dict(volumes=catalog,removed=[])).encode())
     got=a.snapshot(tree,step,c);self.assertEqual(got['records'],{});self.assertEqual(len(got['originals']),step-2)
    prior=None
    for step,i,indices in ((6,0,(0,)),(7,1,(0,)),(8,1,(0,1)),(9,2,(0,))):
     k=c.KEYS[i];lines=c.ROWS[i][2].splitlines();rev='import-1:'+k[6:]
     record=dict(paragraphCount=len(lines),page=indices[-1],visited=[0],extracts=[dict(index=j,text=lines[j],capturedRevision=rev,dwellRevision=rev) for j in indices])
     records[k]=json.dumps(record).encode();records[k+'.paragraph']=indices[-1];pref.write_bytes(plistlib.dumps(records))
     got=a.snapshot(tree,step,c);self.assertEqual(got['anchors'][k],indices[-1]);self.assertEqual(len(got['extracts'][k]),len(indices))
     if prior:
      for pk,rows in prior['extracts'].items():
       for line in rows:self.assertIn(line,got['extracts'][pk])
     prior=got
    # A committed prior record cannot be replaced by a matching visible quote
    # without the actual captured/dwell revision and selected source anchor.
    k=c.KEYS[1];bad=json.loads(records[k]);bad['extracts'][1].pop('dwellRevision');records[k]=json.dumps(bad).encode();pref.write_bytes(plistlib.dumps(records))
    with self.assertRaises(a.Pending):a.snapshot(tree,9,c)
    bad['extracts'][1]['capturedRevision']='import-1:'+'b'*64;records[k]=json.dumps(bad).encode();pref.write_bytes(plistlib.dumps(records))
    with self.assertRaises(ValueError):a.snapshot(tree,9,c)
   finally:tree.close()
 def test_callback_prefix_immutable_and_no_unexpected(self):
  c=self.c;token=str(uuid.uuid4()).upper();now=time.time()
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp).resolve();x=a.Admission.__new__(a.Admission);x.c=c;x.trees={};x.events={}
   class Prefix:pass
   class Native:pass
   x.prefix=Prefix();x.prefix.token=token;x.native=Native();x.native.since=now-1
   for b in (a.APP,*self.n.DONORS):
    p=root/b;p.mkdir();(p/'Documents').mkdir();x.trees[b]=self.fs.Tree(p)
   try:
    for spec in a.PLAN[0]:
     tree,folder,name=x.path(spec);d=tree.path.joinpath(*folder);d.mkdir(exist_ok=True)
     raw=json.dumps(dict(schema=a.SCHEMA,token=token,bundle=spec[0],pid='123',epoch=str(time.time()),event=spec[1],file=spec[2],digest=c.sha(c.RAW[2]),key='-',paragraph='-',recordSHA256='-')).encode()
     (d/name).write_bytes(raw)
    r=(b'',None,'',time.time());x.events=x.callbacks(0,r)
    self.assertEqual(x.callbacks(0,r),x.events)
    tree,folder,name=x.path(a.PLAN[0][0]);p=tree.path.joinpath(*folder,name);raw=p.read_bytes();p.write_bytes(raw)
    with self.assertRaises(ValueError):x.callbacks(0,r)
    # Exact same bytes but different file stamp are not immutable evidence.
   finally:
    for t in x.trees.values():t.close()
 def test_owned_probe_and_build_plan(self):
  raw=probe.render(REPO);self.assertIn(b'/DuoReader.app/DuoReader',raw);self.assertIn(b'/OrbitCourier.app/OrbitCourier',raw);self.assertNotIn(b'/DuoBootCapabilityProbe.app',raw)
  cmds=plan.build_commands(Path('/tmp/private-f04'),Path('/tmp/private-tools/xcodegen'));self.assertEqual(len(cmds),8)
  self.assertEqual(sum('build-for-testing' in cmd for _,cmd in cmds),1);self.assertEqual(sum('build' in cmd for _,cmd in cmds),3)
  u=str(uuid.uuid4()).upper();args=plan.test_command(Path('/tmp/DuoReader_iphonesimulator27.3-arm64.xctestrun'),u,Path('/tmp/F04Late.xcresult'));self.assertIn('-only-testing:'+plan.CASE,args);self.assertIn('platform=iOS Simulator,id='+u,args);self.assertIn('NO',args)
 def test_real_admission_logic_with_explicit_synthetic_inputs(self):
  # No genuine app, test/native constructor, UI, or receipt. Actual first10
  # code against isolated disposable fixture state; one corrupted callback
  # deliberately blocks current ACK while retaining prior evidence.
  c=self.c
  for fail in (False,True):
   with self.subTest(fail=fail),tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve();data=self.fixture(root);runner=root/'runner';(runner/'Documents').mkdir(parents=True);runner=self.fs.Tree(runner)
    token=str(uuid.uuid4()).upper();folder=runner.path/'Documents'/('f04-late-runner-'+token);folder.mkdir();since=time.time()-2;catalog=[];records={}
    trees={a.APP:data}
    for b in self.n.DONORS:
     p=root/b;(p/'Documents').mkdir(parents=True);trees[b]=self.fs.Tree(p)
    try:
     class SyntheticTest:
      def poll(self):return None
     class SyntheticNative:pass
     x=a.Admission.__new__(a.Admission);x.n=self.n;x.fs=self.fs;x.t=self.t;x.c=c;x.native=SyntheticNative();x.native.data=data;x.native.runner=runner;x.native.since=since;x.test=SyntheticTest();x.deadline=time.monotonic()+10;x.prefix=a.Prefix(runner,c,since);x.trees=trees;x.events={};x.states={};x.processes={};x.prior_epoch=since
     x.verify_bundles=lambda end,bundle:None
     x.observe=lambda bundle,pid,end:(pid,int(since)+1,0)
     actual_inspect=x.prefix.inspect;made=set()
     def inspect(step,temp=None):
      if step not in made:
       made.add(step)
       if 3<=step<=5:
        i=(2,1,0)[step-3];key=c.KEYS[i];catalog.insert(0,dict(id=key[6:],title=c.ROWS[i][1],file=key[6:]+'.txt',source=None))
        col=data.path/'Library/Application Support/Collection';(col/(key[6:]+'.txt')).write_bytes(c.RAW[i]);(col/'index.json').write_bytes(json.dumps(dict(volumes=catalog,removed=[])).encode())
       if step>=6:
        i,indices=((0,(0,)),(1,(0,)),(1,(0,1)),(2,(0,)))[step-6];key=c.KEYS[i];lines=c.ROWS[i][2].splitlines();rev='import-1:'+key[6:]
        records[key]=json.dumps(dict(paragraphCount=len(lines),page=indices[-1],visited=[0],extracts=[dict(index=j,text=lines[j],capturedRevision=rev,dwellRevision=rev) for j in indices])).encode();records[key+'.paragraph']=indices[-1]
        (data.path/'Library/Preferences'/(a.APP+'.plist')).write_bytes(plistlib.dumps(records))
       for bundle,event,file,para in a.PLAN[step]:
        i=next(i for i,(_,title,_) in enumerate(c.ROWS) if file==title+'.txt');key=c.KEYS[i]
        p=trees[bundle].path/'Documents'/('f04-files-'+token);p.mkdir(exist_ok=True)
        name=event+'-'+file+('-'+para if event=='dwell' else '')+'.json'
        raw=dict(schema=a.SCHEMA,token=token,bundle=bundle,pid='123',epoch=str(time.time()),event=event,file=file,
                 digest=c.sha(c.RAW[i]) if event!='import' else '-',key=key if event=='dwell' else '-',paragraph=para,recordSHA256=a.sha(records[key]) if event=='dwell' else '-')
        if fail and step==4:raw['digest']='bad'
        (p/name).write_bytes(json.dumps(raw).encode())
       (folder/(a.STAGES[step]+'.request')).write_bytes(json.dumps(dict(schema=c.SCHEMA,token=token,stage=a.STAGES[step],nonce=str(uuid.uuid4()).upper())).encode())
      return actual_inspect(step,temp)
     x.prefix.inspect=inspect
     if fail:
      with self.assertRaises(ValueError):x.run()
      self.assertFalse((folder/(a.STAGES[4]+'.ack')).exists());self.assertEqual(tuple(x.prefix.prior),a.STAGES[:4])
     else:
      prior=x.run();self.assertEqual(tuple(prior),a.STAGES);self.assertEqual(len(x.events),13);x.check_final_prefix()
      # Same-byte ACK rewrite is forbidden even though nonce text matches.
      p=folder/(a.STAGES[0]+'.ack');p.write_bytes(p.read_bytes())
      with self.assertRaises(ValueError):x.check_final_prefix()
    finally:
     for tree in trees.values():tree.close()
     runner.close()
if __name__=='__main__':unittest.main()
