"""Exact patch/reverse and source-bounded synthetic speech-stop interleavings."""
import hashlib,pathlib,subprocess as sp,sys,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
REPO=pathlib.Path(sys.argv.pop(1)).resolve()
HEAD="f549701c7f732165066da2941fc3d40ec8e8fa63"
PATH="DuoReader/ReadingLamp.swift"
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*args):return sp.check_output(["git","--no-replace-objects","-C",str(REPO),*args],timeout=60)
def blob(path,want):
 b=git("show",HEAD+":"+path);assert sha(b)==want;return b
class Request:
 def __init__(self,owner):self.owner=owner;self.cancelled=False
class Projection:
 # Abstract serial speaker queue and MainActor-owned active request.
 # No AVSpeech synthesizer, actual UI reachability or audio session claim.
 def __init__(self,patched):
  self.patched=patched;self.current=None;self.events=[];self.q=[];self.active={}
 def request(self,owner):
  r=Request(owner);self.active[owner]=r;self.q.append(("read",r));return r
 def stop(self,owner):
  r=self.active.pop(owner,None)
  if r:r.cancelled=True
  if not self.patched or r is not None:self.q.append(("stop",r))
 def terminal(self,r):self.q.append(("terminal",r))
 def drain(self):
  while self.q:
   op,r=self.q.pop(0)
   if op=="read":
    if r.cancelled:continue
    self.current=r;self.events.append(("speak",r))
   elif op=="stop":
    if self.patched and self.current is not r:continue
    self.current=None;self.events.append(("stop",r))
   elif op=="terminal" and self.current is r:
    self.current=None;self.events.append(("terminal",r))
class Cases(unittest.TestCase):
 def test_exact_source_and_patch(self):
  raw=blob(PATH,"7fd40985ed3d7077ba3e5e516c9c8b04387c734344ec81cf644471e23bd7add0")
  terminal=blob("ci/audio-terminal-exact-inert/ReadingLamp.swift.patch","3de539c2e4cae9b63774134f28c29bc5c2b6f88e15ee5251147335d6911f7c8e")
  settings=blob("DuoReader/LampSettings.swift","40d65c4b16f638d66918c8cabcc26ad08195d2ab432cf8f7340187334ae742ab")
  self.assertIn(b"LampVoice(sharing: reader)",settings)
  self.assertIn(b".onDisappear { sample.stop() }",settings)
  self.assertIn(b".onChange(of: profile) { sample.stop() }",settings)
  self.assertIn(b"init(sharing voice: LampVoice) { speaker = voice.speaker }",raw)
  patch=HERE/"shared-stop.patch"
  self.assertEqual(sha(patch.read_bytes()),"f61ab91efc56bb04beb2207153f3cfdb636791ce66779e23fd69a79d492e2062")
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d);f=p/PATH;f.parent.mkdir();f.write_bytes(raw);t=p/"terminal.patch";t.write_bytes(terminal)
   def apply(path,*args):return sp.check_output(["git","apply",*args,str(path)],cwd=p,timeout=20)
   apply(t,"--check","--whitespace=error");apply(t,"--whitespace=error");before=f.read_bytes()
   self.assertEqual(sha(before),"bb116e6074ee6ca3bddb6b53118e094681f57915a319ec3900bbb369c0dd7d6e")
   self.assertEqual(apply(patch,"--numstat","-z").split(b"\t",2)[2].rstrip(b"\0"),PATH.encode())
   apply(patch,"--check","--whitespace=error");apply(patch,"--whitespace=error");after=f.read_bytes()
   self.assertEqual(sha(after),"d6b629a685e3fdf3d3635192c801f6af842c05dfdd5c1e2b5e07beb328ee6a4e")
   self.assertIn(b"current = nil\n            reply = nil\n            synth?.stopSpeaking",before)
   self.assertIn(b"guard let request else { return }\n        queue.async { [self] in\n            guard currentRequest === request else { return }",after)
   self.assertIn(b"current = item\n            currentRequest = request\n            reply = update",after)
   self.assertIn(b"self.currentRequest = nil\n            action(nil, error)",after)
   self.assertIn(b"let request = active\n        request?.cancel()\n        active = nil\n        playing = false\n        highlight = nil\n        studio.stop(reset: false)\n        speaker.stop(request)\n        releaseMedia()",after)
   # The terminal helper, range/callback guards, and all views remain unchanged.
   self.assertEqual(before[before.index(b"enum LampSpeechTerminal"):before.index(b"private final class LampSpeaker")],after[after.index(b"enum LampSpeechTerminal"):after.index(b"private final class LampSpeaker")])
   self.assertEqual(before[before.index(b"private struct BalancedVerse"):],after[after.index(b"private struct BalancedVerse"):])
   apply(patch,"--reverse","--check");apply(patch,"--reverse");self.assertEqual(f.read_bytes(),before)
   apply(t,"--reverse");self.assertEqual(f.read_bytes(),raw)
 def test_inactive_old_owner_after_new_admit(self):
  for fixed in (False,True):
   m=Projection(fixed);r=m.request("reader");m.drain();m.stop("preview");m.drain()
   self.assertIs(m.current,r if fixed else None)
 def test_delayed_old_owner_stop_after_new_admit(self):
  for fixed in (False,True):
   m=Projection(fixed);a=m.request("preview");m.drain();m.request("reader");m.stop("preview");m.drain()
   self.assertIs(m.current,m.active["reader"] if fixed else None);self.assertTrue(a.cancelled)
 def test_matching_current_stop_once_and_late_terminal(self):
  m=Projection(True);r=m.request("reader");m.drain();m.stop("reader");m.stop("reader");m.terminal(r);m.drain()
  self.assertIsNone(m.current);self.assertTrue(r.cancelled);self.assertEqual(m.events,[("speak",r),("stop",r)])
 def test_stop_before_submit(self):
  m=Projection(True);r=m.request("reader");m.stop("reader");m.drain()
  self.assertTrue(r.cancelled);self.assertEqual(m.events,[]);self.assertIsNone(m.current)
 def test_stop_then_replacement_same_owner(self):
  m=Projection(True);a=m.request("reader");m.drain();m.stop("reader");b=m.request("reader");m.terminal(a);m.drain()
  self.assertIs(m.current,b);self.assertEqual(m.events,[("speak",a),("stop",a),("speak",b)])
 def test_terminal_and_following_old_stop(self):
  m=Projection(True);a=m.request("preview");m.drain();m.terminal(a);m.request("reader");m.stop("preview");m.drain()
  self.assertIs(m.current,m.active["reader"]);self.assertIn(("terminal",a),m.events)
 def test_old_terminal_does_not_consume_new(self):
  m=Projection(True);a=m.request("preview");m.drain();m.stop("preview");b=m.request("reader");m.terminal(a);m.terminal(b);m.terminal(b);m.drain()
  self.assertEqual(m.events,[("speak",a),("stop",a),("speak",b),("terminal",b)])
if __name__=="__main__":unittest.main()
