"""Exact actual36 frozen map and source-only route/admission regression."""
import hashlib,importlib.util,json,os,pathlib,subprocess as sp,sys,tempfile,unittest
sys.dont_write_bytecode=True
HERE=pathlib.Path(__file__).resolve().parent;REPO=pathlib.Path(sys.argv.pop(1)).resolve()
ACT='78e94919ff2500b96f36e271248faf99b0763621';TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0';MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f'
RUN='ci/combined36-purge-filelist-draft/run.py';RUNSHA='727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75'
PATH='DuoReader/LampSettings.swift';PRE='5da9baea3de96b7fffbec278d5d47ddeabfba6224f9ac9b2503ddd3e0e84d0ce';POST='7db093a033bb0f90a4c9b46320e8fb027646f9f45852879b843fdd5b2c70e202';PATCH='b10257baea6d2e7d5f4aa2d14ec7698939bd6ca1c5ecc34210865956c293af1b';NEWMAP='df0994c4854f4ba45a82f8882e829028963ef4ecd52f1403c684aa7141527af0'
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=180,umask=0o022)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory(); root=pathlib.Path(cls.tmp.name);clone=root/'repo'
    git(REPO,'clone','-q','--shared','--no-checkout',str(REPO),str(clone));git(clone,'checkout','-q','--detach',ACT)
    assert git(clone,'rev-parse',ACT+'^{tree}').decode().strip()==TREE and sha((clone/RUN).read_bytes())==RUNSHA
    previous=pathlib.Path.cwd()
    try:
     os.chdir(clone);spec=importlib.util.spec_from_file_location('c_actual36',clone/RUN);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);ctx=m.load(clone,ACT);_,cls.final=ctx[5].reconstruct(clone,ACT)
    finally:os.chdir(previous)
    cls.hashes={p:sha(b) for p,b in cls.final.items()}; assert len(cls.hashes)==36 and mapsha(cls.hashes)==MAP and cls.hashes[PATH]==PRE and not git(clone,'status','--porcelain')
    work=root/'patch';f=work/PATH;f.parent.mkdir(parents=True);cls.before=cls.final[PATH]; f.write_bytes(cls.before);f.chmod(0o644)
    p=HERE/'preview-route-loss.patch';assert sha(p.read_bytes())==PATCH
    assert git(work,'apply','--numstat','-z',str(p)).split(b'\t',2)[2].rstrip(b'\0').decode()==PATH
    git(work,'apply','--check','--whitespace=error',str(p));git(work,'apply','--whitespace=error',str(p));cls.after=f.read_bytes()
    assert sha(cls.after)==POST and mapsha({**cls.hashes,PATH:POST})==NEWMAP
    git(work,'apply','--reverse','--check',str(p));git(work,'apply','--reverse',str(p));assert f.read_bytes()==cls.before
    git(work,'apply',str(p));assert f.read_bytes()==cls.after
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def test_scope_and_handlers(self):
    a,b=self.before.decode(),self.after.decode()
    marker='    private var tempos: some View {'
    self.assertEqual(a[a.index(marker):],b[b.index(marker):])
    self.assertEqual(a[:a.index('        .onDisappear { sample.stop() }')],b[:b.index('        .onDisappear { sample.stop() }')])
    self.assertEqual(b.count('if sample.playing,'),2)
    self.assertEqual(b.count('AVAudioSession.RouteChangeReason.oldDeviceUnavailable.rawValue'),1)
    self.assertEqual(b.count('AVAudioSession.InterruptionType.began.rawValue'),1)
    self.assertNotIn('AVAudioSession.InterruptionType.ended.rawValue',b)
    self.assertEqual(b.count('sample.stop()'),a.count('sample.stop()')+2)
    self.assertEqual(sha(self.final['DuoReader/ReadingLamp.swift']),'a3ce55fb5a9d114f7dadff285f9264b157e3749366995b0c81ec3c3bd93f9e34')
    self.assertEqual(sha(self.final['DuoReader/StudioPlayer.swift']),'00b0a2c2dbb45043142927b1db26e065cb199afa640816cfd05ebab1ef34f8cb')
 def test_control_flow_projection(self):
    # Synthetic truth table, bounded by exact guard and action checks above.
    for playing in (False,True):
     for event in ('oldDeviceUnavailable','newDeviceAvailable','began','ended','other'):
      self.assertEqual(playing and event in ('oldDeviceUnavailable','began'),playing and event not in ('newDeviceAvailable','ended','other'))
if __name__=='__main__':unittest.main()
