import pathlib,sys,subprocess,hashlib,tempfile
s=pathlib.Path(sys.argv[1]); raw=s.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="7fd40985ed3d7077ba3e5e516c9c8b04387c734344ec81cf644471e23bd7add0"
d=pathlib.Path(__file__).resolve().parent
p=d/"ReadingLamp.swift.patch"
assert hashlib.sha256(p.read_bytes()).hexdigest()=="3de539c2e4cae9b63774134f28c29bc5c2b6f88e15ee5251147335d6911f7c8e"
with tempfile.TemporaryDirectory() as t:
 t=pathlib.Path(t); f=t/"DuoReader/ReadingLamp.swift"; f.parent.mkdir();f.write_bytes(raw)
 def git(*opts):subprocess.run(["git","apply",*opts,str(p)],cwd=t,check=True)
 git("--check");git()
 c=f.read_bytes()
 assert hashlib.sha256(c).hexdigest()=="bb116e6074ee6ca3bddb6b53118e094681f57915a319ec3900bbb369c0dd7d6e"
 for src in (raw,c):
  assert src.count(b"current = nil\n            reply = nil\n            synth?.stopSpeaking(at: .immediate)")==1
  assert src.count(b"guard let self, self.active === request else { return }")>=1
  assert src.count(b"self.stop()\n                    self.notice = error")==1
 h=c[c.index(b"// Terminal callbacks"):c.index(b"private final class LampSpeaker")]
 specimen=(d/"LampTerminalChecks.swift").read_bytes()
 assert specimen.count(h)==1
 git("--reverse","--check");git("--reverse");assert f.read_bytes()==raw
 print("LAMP_EXACT_TWO_HUNK_APPLY_REVERSE_OK",flush=True)
 if len(sys.argv)==3:
  driver=t/"main.swift";driver.write_bytes(specimen)
  subprocess.run([sys.argv[2],"-swift-version","5",str(driver)],check=True)
