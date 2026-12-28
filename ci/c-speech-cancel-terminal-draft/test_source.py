"""Exact compiled36 source and synthetic cancellation projection, no native."""
import hashlib,importlib.util,json,os,pathlib,shutil,subprocess as sp,sys,tempfile,unittest
sys.dont_write_bytecode=True
HERE=pathlib.Path(__file__).resolve().parent;REPO=pathlib.Path(sys.argv.pop(1)).resolve()
ACT='78e94919ff2500b96f36e271248faf99b0763621';TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0';MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f'
AUDIT='73984dbb402becaf523ff985652e9143aceeb116';AUDIT_TREE='e5514fe142f1305af07a8b84dc9686868b4b9f1e'
RUN='ci/combined36-purge-filelist-draft/run.py';RUNSHA='727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75'
PATH='DuoReader/ReadingLamp.swift';PRE='a3ce55fb5a9d114f7dadff285f9264b157e3749366995b0c81ec3c3bd93f9e34';POST='d23ee8a9a0c5a6ae8581b80b2952432dcd0cd0d2b04e474c3798e0daf4bcf6e6';PATCH='3de539c2e4cae9b63774134f28c29bc5c2b6f88e15ee5251147335d6911f7c8e';NEWMAP='2b353c6c3e12e081542547cfd86d1e592c95d18d98d12f4b3de0dd913d6edafc'
HELPER='57bf0b2805cd2214d98102a71d4b8a02c8122b6cda79ecde38c502de4f848e92'
FIXTURE='ab5cb9b101fc903163946dbd1bac4ff0f327cb487d7aac1dc969519db5e4ee4a'
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=180,umask=0o022)
def extract(b):
 start=b.index(b'// Terminal callbacks can arrive out of order')
 end=b.index(b'private final class LampSpeaker:',start)
 result=b'import Foundation\n\n'+b[start:end]
 if sha(result)!=HELPER:raise ValueError('exact pure helper')
 return result
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory(); root=pathlib.Path(cls.tmp.name);clone=root/'repo'
    git(REPO,'clone','-q','--shared','--no-checkout',str(REPO),str(clone));git(clone,'checkout','-q','--detach',ACT)
    assert git(clone,'rev-parse',ACT+'^{tree}').decode().strip()==TREE and sha((clone/RUN).read_bytes())==RUNSHA
    assert git(clone,'rev-parse',AUDIT+'^{tree}').decode().strip()==AUDIT_TREE
    git(clone,'merge-base','--is-ancestor',ACT,AUDIT)
    assert git(clone,'show',AUDIT+':'+RUN)==(clone/RUN).read_bytes()
    previous=pathlib.Path.cwd()
    try:
     os.chdir(clone);spec=importlib.util.spec_from_file_location('c_cancel_actual36',clone/RUN);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);ctx=m.load(clone,ACT);_,cls.final=ctx[5].reconstruct(clone,ACT)
    finally:os.chdir(previous)
    cls.hashes={p:sha(b) for p,b in cls.final.items()};assert len(cls.hashes)==36 and mapsha(cls.hashes)==MAP and cls.hashes[PATH]==PRE and not git(clone,'status','--porcelain')
    work=root/'patch';f=work/PATH;f.parent.mkdir(parents=True);cls.before=cls.final[PATH];f.write_bytes(cls.before);f.chmod(0o644)
    p=HERE/'speech-cancel-terminal.patch';assert sha(p.read_bytes())==PATCH
    assert git(work,'apply','--numstat','-z',str(p)).split(b'\t',2)[2].rstrip(b'\0').decode()==PATH
    git(work,'apply','--check','--whitespace=error',str(p));git(work,'apply','--whitespace=error',str(p));cls.after=f.read_bytes()
    assert sha(cls.after)==POST and mapsha({**cls.hashes,PATH:POST})==NEWMAP
    git(work,'apply','--reverse','--check',str(p));git(work,'apply','--reverse',str(p));assert f.read_bytes()==cls.before
    cls.helper=extract(cls.after);cls.host=root/'host';cls.host.mkdir()
    (cls.host/'LampSpeechTerminal.swift').write_bytes(cls.helper)
    raw=(HERE/'SpeechTerminalChecks.swift').read_bytes();assert sha(raw)==FIXTURE;(cls.host/'SpeechTerminalChecks.swift').write_bytes(raw)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def test_actual_old_gap_and_exact_new_delegate(self):
    a,b=self.before.decode(),self.after.decode()
    delim='@MainActor\nfinal class LampVoice: ObservableObject'
    self.assertEqual(a[a.index(delim):],b[b.index(delim):]) # All voice/UI behavior unchanged.
    self.assertNotIn('didCancel utterance:',a)
    self.assertEqual(a.count('didFinish utterance:'),1)
    self.assertEqual(b.count('didCancel utterance:'),1)
    self.assertEqual(b.count('didFinish utterance:'),1)
    self.assertIn('complete(utterance, error: nil)',b)
    self.assertIn('complete(utterance, error: "语音已中断，点击播放继续")',b)
    self.assertIn('let action = LampSpeechTerminal.take(utterance, current: &self.current, reply: &self.reply)',b)
    self.assertIn('action(nil, error)',b)
    self.assertEqual(a.count('guard let self, self.active === request, self.highlight == nil else { return }'),2)
    self.assertIn('self.offset = absolute.location\n                    self.spokenRange = absolute\n                    self.highlight = absolute',a)
    self.assertIn('} else if let error {\n                    self.stop()\n                    self.notice = error',a)
    self.assertIn('guard let self, self.active === request else { return }',a)
    stop=a.split('    func stop() {',2)[2].split('    func move',1)[0]
    for line in ('active = nil','playing = false','highlight = nil','speaker.stop()','releaseMedia()'):
     self.assertIn(line,stop)
    for line in ('offset =','spokenRange =','speak()'):
     self.assertNotIn(line,stop)
    oldSpeakerStop=a.split('    func stop() {',2)[1].split('    private let catalogLock',1)[0]
    self.assertIn('current = nil\n            reply = nil',oldSpeakerStop)
    self.assertIn('guard current === utterance else { return nil }',self.helper.decode())
    self.assertIn('current = nil\n        let action = reply\n        reply = nil\n        return action',self.helper.decode())
 def test_synthetic_old_new_projection(self):
    # Source-bounded interleaving: genuine current cancel after accepted
    # range used to have no handler and watchdog cannot act after highlight.
    # This is a projection, not an iOS delegate/audio execution.
    live,old=object(),object()
    for patched in (False,True):
     state=dict(current=live,active=live,playing=True,highlight=(8,3),spoken=(8,3),offset=8,notice='',replies=0)
     def terminal(token,cancel):
      if state['current'] is not token or (cancel and not patched):return
      state['current']=None;state['replies']+=1
      if state['active'] is not token:return
      state['active']=None;state['playing']=False;state['highlight']=None
      state['notice']='interrupted' if cancel else 'finished'
     terminal(old,True);terminal(old,False)
     self.assertEqual(state['replies'],0)
     terminal(live,True)
     self.assertEqual(state['playing'],not patched)
     self.assertEqual(state['offset'],8);self.assertEqual(state['spoken'],(8,3))
     self.assertEqual(state['replies'],int(patched))
     if patched:
      terminal(live,False);self.assertEqual(state['replies'],1)
      self.assertEqual(state['notice'],'interrupted')
     # Explicit stop revoked active/current before late finish/cancel.
     state.update(current=None,active=None,playing=False,highlight=None)
     replies=state['replies'];terminal(live,True);terminal(live,False)
     self.assertEqual(state['replies'],replies);self.assertFalse(state['playing'])
 def test_exact_pure_swift_if_available(self):
    sw=shutil.which('swiftc')
    if not sw:self.skipTest('Swift unavailable: pure fixture prepared, not executed')
    sp.run([sw,'-swift-version','5','-parse-as-library','LampSpeechTerminal.swift','SpeechTerminalChecks.swift','-o','check'],cwd=self.host,check=True,timeout=90)
    out=sp.check_output([str(self.host/'check')],cwd=self.host,timeout=10)
    self.assertEqual(out,b'C_SPEECH_TERMINAL_IDENTITY_HOST_OK\n')
if __name__=='__main__':unittest.main()
