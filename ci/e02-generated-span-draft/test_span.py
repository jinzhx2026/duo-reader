"""Complete unmocked original E02 binding 80s/0.5s synthetic counterexample and positive."""
import hashlib,importlib.util,io,json,os,shutil,sys,tempfile,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
# The test is installed in repo/ci after source freeze; no synthetic native claims.
sys.path[:0]=[str(REPO/'ci/e02-continuous-host-draft'),str(REPO/'ci')];saved=sys.argv[:];sys.argv=[sys.argv[0],str(REPO),REF];import test_host as t;import test_d09_original_gate as f;sys.argv=saved
s=importlib.util.spec_from_file_location('e02_gross_span_test',HERE/'span.py');v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
h=t.h;p,record=h.source_modules();_,_,_,g=h.modules(False);g.CASES={h.CASE};g.CLIPS=h.CLIPS
class Tests(unittest.TestCase):
 def fixture(self,out,spans=(.5,.5),origins=(0,0)):
    rows,_=t.Tests().synthetic(out);phone=json.loads((out/'phone.json').read_text());phone.update(model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',pixels=g.PIXELS,display='1');(out/'phone.json').write_text(json.dumps(phone));(out/'displays.txt').write_text(f.MAP);ev=[];pts=[]
    for i,name in enumerate(h.CLIPS):
     values=[origins[i]+j*.25 for j in range(round(spans[i]*4)+1)];movie=out/(name+'.mp4');f.make_fixture(movie,values,g.PIXELS);base=100+i*200;end=base+80
     for phase,stamp,fields in [('request',base+.1,dict(runner=base,display='1',codec='hevc')),('ready',base+1,{}),('released',base+2,{}),('result',end+.1,dict(runner=end)),('stop',end+1,dict(alive=True,exit=0,size=movie.stat().st_size)),('original',end+2,dict(sha256=g.d09.movie_digest(movie)))]:ev.append(dict(clip=name,phase=phase,epoch=stamp,**fields))
     pts.extend(f'{name} {j} {x}' for j,x in enumerate(values));pts.append(f'DECODED {name} {len(values)} maxGap 0.25')
    (out/'clips.jsonl').write_text('\n'.join(map(json.dumps,ev)));(out/'pts.txt').write_text('\n'.join(pts));arms={'E02_CAPTURE_ARM 01-note start 1':'E02_CAPTURE_ARM 01-note start 100','E02_CAPTURE_ARM 01-note end 2':'E02_CAPTURE_ARM 01-note end 180','E02_CAPTURE_ARM 02-reopen start 3':'E02_CAPTURE_ARM 02-reopen start 300','E02_CAPTURE_ARM 02-reopen end 4':'E02_CAPTURE_ARM 02-reopen end 380'}
    result=g.verify(out,case=h.CASE);rows=[arms.get(x,x) for x in rows];rows[-1]='E02 ORIGINAL SAMPLE GATE OK '+json.dumps(dict(experiment=h.EXPERIMENT,case=h.CASE,originals=result['originals']),sort_keys=True);(out/'run.log').write_text('\n'.join(rows)+'\n');return h.binding(out,REF,prepared=False,require_gate=True)[0]
 def test_exact_full_old_counterexample_and_plausible_positive(self):
    with tempfile.TemporaryDirectory() as d:
     out=Path(d);result=self.fixture(out);self.assertEqual([result['originals'][n]['count'] for n in h.CLIPS],[3,3])
     with self.assertRaisesRegex(ValueError,'gross original span'):v.coverage(out,prepared=False)
    with tempfile.TemporaryDirectory() as d:
     out=Path(d);self.fixture(out,(79,79));result=v.coverage(out,prepared=False);self.assertEqual([result[n]['spanSeconds'] for n in h.CLIPS],[79,79]);self.assertEqual(result[h.CLIPS[0]]['readyToFinishSeconds'],79);self.assertEqual(result[h.CLIPS[0]]['releaseToFinishSeconds'],78)
 def test_each_arm_and_bounds(self):
    for spans,origins in (((79,.5),(0,0)),((.5,79),(0,0)),((88,79),(0,0)),((79,79),(1.25,0)),((79,79),(-.25,0))):
     with self.subTest(spans=spans,origins=origins),tempfile.TemporaryDirectory() as d:
      out=Path(d);self.fixture(out,spans,origins)
      with self.assertRaisesRegex(ValueError,'gross original span'):v.coverage(out,prepared=False)
 def test_exact_derived_shell_reversal_and_sender_receiver_marker(self):
    from unittest.mock import patch
    for name in ('run.sh','seal.sh'):
     self.assertEqual(v.derived_shell(name).replace(b'ci/e02-generated-span-draft/span.py',b'ci/e02-generated-scope-draft/adapter.py'),v.a.derived_shell(name))
    with tempfile.TemporaryDirectory() as d:
     root=Path(d);self.fixture(root,(79,79));span=v.coverage(root,prepared=False);log=root/'run.log';raw=log.read_bytes();m=v.a.engine(REF,False)
     # Only synthetic transport's previously-evidenced generated native binding
     # is mocked; actual original h.binding and raw table verify ran above.
     m.native_binding=lambda root,mode:{'syntheticPreviousBinding':True}
     with patch.object(v.a,'engine',return_value=m):m=v.engine(REF,False)
     with self.assertRaisesRegex(ValueError,'span marker'):m.native_binding(root,'phone')
     log.write_bytes(raw+(v.MARK+v.a.g.canonical(span).decode()+'\n').encode());self.assertEqual(m.native_binding(root,'phone')['originalGrossSpan'],span)
     log.write_bytes(raw+(v.MARK+'{}\n').encode())
     with self.assertRaisesRegex(ValueError,'span marker'):m.native_binding(root,'phone')
 def add_synthetic_build(self,root):
    a=v.a;audit=a.g.load_audit(REPO);plists={n:a.g.blob(audit.canonical(data)) for n,data in audit.EXPECTED.items()};pbx=a.g.blob(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist; E02ContinuousNoteTests.swift');before=dict(plists=plists,pbx=pbx);required=a.required_manifest(REF);sourceRoot=str(root.resolve());filelists={n:a.g.blob(('\n'.join(sourceRoot+'/'+p for p in paths)+'\n').encode()) for n,paths in required.items()};build=dict(version=a.VERSION,commit=REF,case=h.CASE,sourceRoot=sourceRoot,before=before,after=before,filelists=filelists,required=required);raw=a.g.canonical(build);(root/a.BUILD).write_bytes(raw);log=root/'run.log';rows=log.read_text().splitlines();i=next(i for i,x in enumerate(rows) if x.startswith('E02_CAPTURE_CASE '));rows.insert(i,'E02 GENERATED BUILD OK '+a.sha(raw));log.write_text('\n'.join(rows)+'\n')
 def test_full_unmocked_combined_receipt_admission(self):
    # Synthetic metadata only; both original and generated-build bindings,
    # real MP4-table parser, TAR sender/receiver and gross span are unmocked.
    with tempfile.TemporaryDirectory() as d:
     root=Path(d);self.fixture(root);self.add_synthetic_build(root);old=v.a.engine(REF,False);new=v.engine(REF,False);stream=io.BytesIO();old.pack(root,stream,'pass','phone','123',REF);stream.seek(0);self.assertEqual(old.check_bundle(stream,'phone','123',REF),'pass');stream.seek(0)
     with self.assertRaisesRegex(ValueError,'gross original span'):new.check_bundle(stream,'phone','123',REF)
     with self.assertRaisesRegex(ValueError,'gross original span'):new.pack(root,io.BytesIO(),'pass','phone','123',REF)
    with tempfile.TemporaryDirectory() as d:
     root=Path(d);self.fixture(root,(79,79));self.add_synthetic_build(root);new=v.engine(REF,False);span=v.coverage(root,prepared=False);log=root/'run.log';raw=log.read_bytes()
     with self.assertRaisesRegex(ValueError,'span marker'):new.pack(root,io.BytesIO(),'pass','phone','123',REF)
     log.write_bytes(raw+(v.MARK+v.a.g.canonical(span).decode()+'\n').encode());stream=io.BytesIO();new.pack(root,stream,'pass','phone','123',REF);stream.seek(0);self.assertEqual(new.check_bundle(stream,'phone','123',REF),'pass')
if __name__=='__main__':unittest.main()
