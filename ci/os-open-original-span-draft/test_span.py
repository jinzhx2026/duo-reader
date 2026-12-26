"""Full original unmocked OS Open route/storage/cleanup and gross-span metadata regressions, never native."""
import contextlib,io,json,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;CI=HERE.parent;sys.path[:0]=[str(HERE),str(CI),str(CI/'os-open-native-resilience-draft'),str(CI/'share-persistence-draft')];import span as s;import test_open_resilience as o;import test_persistence as t;import test_d09_original_gate as f
p=s.p;g=s.gate;RUN='123';COMMIT='a'*40
class Tests(unittest.TestCase):
 def fixture(self,out,spans=(.5,.5),origins=(0,0)):
    rows,phone,want=o.Tests().fixture();persist=t.synthetic_logs('open').splitlines();log=persist[:1]+rows[1:5]+persist[1:]+rows[7:];
    for before,mark in [('listen-enabled','tools'),('second-listen-enabled','second-tools')]:
     i=next(i for i,x in enumerate(log) if x.startswith('D09 '+before+' '));log.insert(i,'D09 '+mark+' 101.0')
    times={n:103+i*20 for i,n in enumerate(s.MARKS['01-export'])};times.update({n:303+i*2 for i,n in enumerate(s.MARKS['02-import'])});u=o.U;phone.update(model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',ios='27.3',state='Booted',pixels=g.PIXELS,display='1');put=lambda name,x:(out/name).write_text(x if isinstance(x,str) else json.dumps(x));put('phone.json',phone);put('toolchain.txt',o.TOOL.decode());put('displays.txt',f.MAP);put('summary.json',dict(result='Passed',totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0,devicesAndConfigurations=[dict(device=dict(deviceId=u,osVersion='27.3',platform='iOS Simulator'))]));put('checks.json',{k:True for k in p.CORE|{'native_type','first_storage','stopped_storage','second_storage','distinct_processes','source_original'}});ev=[];pts=[]
    for i,name in enumerate(g.CLIPS):
     values=[origins[i]+j*.25 for j in range(round(spans[i]*4)+1)];movie=out/(name+'.mp4');f.make_fixture(movie,values,g.PIXELS);start=100+i*200;finish=start+80
     for phase,epoch,fields in [('request',start+.1,dict(runner=start,display='1',codec='hevc')),('ready',start+1,{}),('released',start+2,{}),('result',finish+.1,dict(runner=finish)),('stop',finish+1,dict(alive=True,exit=0,size=movie.stat().st_size)),('original',finish+2,dict(sha256=g.d09.movie_digest(movie)))]:ev.append(dict(clip=name,phase=phase,epoch=epoch,**fields))
     pts.extend(f'{name} {j} {x}' for j,x in enumerate(values));pts.append(f'DECODED {name} {len(values)} maxGap 0.25')
    put('clips.jsonl','\n'.join(map(json.dumps,ev)));put('pts.txt','\n'.join(pts));put('run.log','\n'.join(log)+'\n');result=g.verify(out,case=s.CASE)
    log=[('D09 '+x.split(' ')[1]+' '+str(times[x.split(' ')[1]])) if x.startswith('D09 ') and x.split(' ')[1] in times else 'D09 ORIGINAL SAMPLE GATE OK '+json.dumps(result) if x.startswith('D09 ORIGINAL SAMPLE GATE OK ') else x for x in log];put('run.log','\n'.join(log)+'\n');old_out,old_d09=p.OUT,p.d09.OUT;p.OUT=p.d09.OUT=out
    try:p.validate('open')
    finally:p.OUT,p.d09.OUT=old_out,old_d09
    self.assertEqual(s.prior.bound((out/'run.log').read_text(),phone,o.TOOL),want);return result,want
 def manifest(self,out):
    files={n:dict(bytes=(out/n).stat().st_size,sha256=g.d09.movie_digest(out/n)) for n in g.MEMBERS};(out/'manifest.json').write_text(json.dumps(dict(version='D09-1',result='pass',run=RUN,commit=COMMIT,files=files,missing=[])))
 def test_old_full_bypass_and_plausible_positive(self):
    with tempfile.TemporaryDirectory() as d:
     out=Path(d);r,_=self.fixture(out);self.assertEqual([x['count'] for x in r['originals'].values()],[3,3]);
     with self.assertRaisesRegex(ValueError,'gross original span'):s.bound(out,require_marker=False)
    with tempfile.TemporaryDirectory() as d:
     out=Path(d);self.fixture(out,(79,79));r=s.bound(out,require_marker=False);self.assertEqual([x['spanSeconds'] for x in r['originals'].values()],[79,79]);self.assertEqual([x['requiredMarkers'] for x in r['originals'].values()],[3,27])
 def test_origin_either_arm_and_upper_bound(self):
    for spans,origins in (((79,.5),(0,0)),((.5,79),(0,0)),((88,79),(0,0)),((79,79),(1.25,0)),((79,79),(-.25,0))):
     with self.subTest(spans=spans,origins=origins),tempfile.TemporaryDirectory() as d:
      out=Path(d);self.fixture(out,spans,origins)
      with self.assertRaisesRegex(ValueError,'gross original span'):s.bound(out,require_marker=False)
 def test_unique_actual_required_UI_timestamps(self):
    with tempfile.TemporaryDirectory() as d:
     out=Path(d);self.fixture(out,(79,79));log=out/'run.log';original=log.read_text();
     for bad in (original.replace('D09 open-reader 309','D09 open-reader 299'),original.replace('D09 second-tools 343','D09 second-tools 399'),original.replace('D09 tools 323\n',''),original+'D09 source-bytes-confirmed 355\n',original.replace('D09 save 143','D09 save NaN')):
      self.assertNotEqual(bad,original);log.write_text(bad)
      with self.assertRaises((ValueError,RuntimeError)):s.bound(out,require_marker=False)
 def test_full_actual_manifest_replay_binding(self):
    with tempfile.TemporaryDirectory() as d:
     out=Path(d);r,cap=self.fixture(out,(79,79));log=out/'run.log';initial=log.read_text();self.assertRaises(ValueError,s.bound,out)
     span=s.bound(out,require_marker=False);result=dict(version='D09-1',experiment=p.EXPERIMENT,route='open',case=s.CASE,run=RUN,commit=COMMIT,test=p.TEST_SHA,observer=p.OBSERVERS['open'][1],originals=r['originals'],capture=cap,grossSpan=span)
     with contextlib.redirect_stdout(io.StringIO()) as stream:s.bind(out)
     marker=stream.getvalue();log.write_text(initial+marker+'PERSIST_RECEIPT_BINDING '+json.dumps(result,sort_keys=True)+'\n');self.manifest(out);self.assertEqual(s.verify(out,RUN,COMMIT),result)
     for bad in (initial+'PERSIST_RECEIPT_BINDING '+json.dumps(result)+'\n',initial+marker+'PERSIST_RECEIPT_BINDING '+json.dumps(dict(result,grossSpan={}))+'\n',initial+marker+marker+'PERSIST_RECEIPT_BINDING '+json.dumps(result)+'\n'):
      log.write_text(bad);self.manifest(out)
      with self.assertRaises((ValueError,RuntimeError)):s.verify(out,RUN,COMMIT)
    with tempfile.TemporaryDirectory() as d:
     out=Path(d);r,cap=self.fixture(out);log=out/'run.log';old=dict(version='D09-1',experiment=p.EXPERIMENT,route='open',case=s.CASE,run=RUN,commit=COMMIT,test=p.TEST_SHA,observer=p.OBSERVERS['open'][1],originals=r['originals'],capture=cap);log.write_text(log.read_text()+'PERSIST_RECEIPT_BINDING '+json.dumps(old)+'\n');self.manifest(out);self.assertEqual(g.verify(out,case=s.CASE,manifest_run=RUN,manifest_commit=COMMIT)['mode'],'manifest-bound-replay')
     with self.assertRaisesRegex(ValueError,'gross original span'):s.verify(out,RUN,COMMIT)
if __name__=='__main__':unittest.main()
