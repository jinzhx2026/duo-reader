"""Actual source prepare and synthetic build/checkpoint/original-evidence shapes only."""
import copy,json,os,stat,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import build_scope as b
import checkpoints as c
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
UID='12345678-9ABC-4DEF-8012-3456789ABCDE';CONTAINER='ABCDEF12-9ABC-4DEF-8012-3456789ABCDE'
def git(r,*a):return sp.check_output(['git','-C',str(r),*a],timeout=120)
class Tests(unittest.TestCase):
 def test_actual_source_prepare_and_exact_three_target_lists(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True)
   git(root,'checkout','-q','--detach',REF)
   regular=root/'Config/Inbox.swift';original=regular.read_bytes()
   regular.chmod(0o600)
   # Never normalize unsafe permissions, links or changed bytes.
   m=b.manifest()
   regular.chmod(0o700)
   with self.assertRaises(RuntimeError):b.checked_source_modes(root,REF,m)
   self.assertEqual(stat.S_IMODE(regular.stat().st_mode),0o700)
   regular.chmod(0o600);regular.write_bytes(original+b'\n')
   with self.assertRaises(RuntimeError):b.checked_source_modes(root,REF,m)
   self.assertEqual(stat.S_IMODE(regular.stat().st_mode),0o600)
   regular.unlink();other=Path(t)/'external.swift';other.write_bytes(original);regular.symlink_to(other)
   with self.assertRaises(RuntimeError):b.checked_source_modes(root,REF,m)
   self.assertTrue(regular.is_symlink());regular.unlink()
   regular.write_bytes(original);regular.chmod(0o600)
   b.prepare(root,REF)
   m=b.verify_prepared(root,REF)
   self.assertEqual(len(m['sources']),91)
   self.assertEqual(regular.read_bytes(),original);self.assertEqual(stat.S_IMODE(regular.stat().st_mode),0o644)
   g=b.module(root,b.GEN,m['supportPins']);audit=g.load_audit(root)
   for n,v in audit.EXPECTED.items():(root/n).write_bytes(audit.canonical(v))
   p=root/b.PBX;p.parent.mkdir();p.write_text('INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;\nA03NormalLaunchUITests.swift')
   b.verify_prepared(root,REF,True);before=b.snapshot(root,m);inter=root/'build/Build/Intermediates.noindex'
   for target,wanted in m['targets'].items():
    f=inter/(target+'.build/Objects-normal/arm64/compiled.SwiftFileList');f.parent.mkdir(parents=True);f.write_text('\n'.join(str(root/n) for n in wanted)+'\n'+str(root.parent/'derived/GeneratedAssetSymbols.swift')+'\n')
   lists=b.filelists(root,m,inter)
   x=dict(version='A03-NORMAL-BUILD-1',commit=REF,case=m['case'],sourceSHA256=b.MANIFEST_SHA,sourceRoot=str(root),before=before,after=copy.deepcopy(before),filelists=lists)
   report=b.validate_evidence(root,REF,x)
   self.assertEqual({k:v['required'] for k,v in report.items()},{'DuoReader':73,'BookShare':2,'DuoReaderUITests':17})
   for target in m['targets']:
    bad=copy.deepcopy(x);raw=g.decode_blob(lists[target],2<<20);needle=str(root/m['targets'][target][0]).encode()
    for alt in (raw.replace(needle,needle+b'.disabled'),raw+needle+b'\n',raw+str(root/'DuoReader/Unexpected.swift').encode()+b'\n'):
     bad['filelists'][target]=g.blob(alt)
     with self.subTest(target=target),self.assertRaises(RuntimeError):b.validate_evidence(root,REF,bad)
   bad=copy.deepcopy(x);bad['after']['pbx']=g.blob(b'bad')
   with self.assertRaises(RuntimeError):b.validate_evidence(root,REF,bad)
   a=root/'DuoReader/ReaderScreen.swift';o=a.read_bytes();a.write_bytes(o+b'\n')
   with self.assertRaises(RuntimeError):b.verify_prepared(root,REF,True)
   a.write_bytes(o)
 def rows(self):
  rows=[]
  for i,phase in enumerate(c.PHASES):
   flow=phase.startswith('flow-');start=10+i*10
   raw=json.dumps({'page':1,'visited':[0,1],'bookmarks':[],'continuous':True if flow else None,'flowPoints':22 if i>=2 else None,'flowPosition':None},sort_keys=True).encode()
   rows.append(dict(phase=phase,device=UID,container=CONTAINER,key=c.KEY,requestEpoch=start,firstReadStart=start+1,firstReadEnd=start+2,secondReadStart=start+3,secondReadEnd=start+4,ackEpoch=start+5,uiAckEpoch=start+6,first=c.blob(raw),second=c.blob(raw)))
  return rows
 def test_exact_checkpoint_stability_and_original_span(self):
  rows=self.rows();r=c.validate(rows,UID,CONTAINER,9,60);self.assertEqual(r['fixedPage'],2)
  for bad in ('other-container','wrong-page','wrong-mode','record-changed','unstable','ack-before','wrong-key','missing','flow-anchor-changed'):
   rs=copy.deepcopy(rows)
   if bad=='other-container':rs[2]['container']=UID
   elif bad=='wrong-page':v=c.parse(c.decode(rs[2]['first']));v['page']=2;rs[2]['first']=rs[2]['second']=c.blob(json.dumps(v).encode())
   elif bad=='wrong-mode':v=c.parse(c.decode(rs[2]['first']));v['continuous']=False;rs[2]['first']=rs[2]['second']=c.blob(json.dumps(v).encode())
   elif bad=='record-changed':v=c.parse(c.decode(rs[1]['first']));v['visited']=[0,1,2];rs[1]['first']=rs[1]['second']=c.blob(json.dumps(v).encode())
   elif bad=='unstable':rs[2]['second']=c.blob(b'{}')
   elif bad=='ack-before':rs[2]['ackEpoch']=10
   elif bad=='wrong-key':rs[2]['key']='another'
   elif bad=='missing':rs.pop()
   else:v=c.parse(c.decode(rs[4]['first']));v['flowPosition']='YQ==';rs[4]['first']=rs[4]['second']=c.blob(json.dumps(v).encode())
   with self.subTest(bad=bad),self.assertRaises(ValueError):c.validate(rs,UID,CONTAINER,9,60)
  self.assertEqual(c.original_span([0,10,30,49],1,2,3,4,50,51,52)['span'],49)
  for pts in ([0,10,10,49],[0,1,2],[3,49],[0,99]):
   with self.assertRaises(ValueError):c.original_span(pts,1,2,3,4,50,51,52)
if __name__=='__main__':unittest.main()
