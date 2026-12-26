"""Exact prior compiled source and terminal admission checks; no app/video runs."""
import hashlib,importlib.util,json,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=Path(sys.argv.pop(1)).resolve()
REF="78e94919ff2500b96f36e271248faf99b0763621"
PRODUCT="DuoReader/LibraryThreshold.swift"
PRE="35cc12bf53e408274ca85ea8effac6373e81863e6a317a6e6f9e377ba0dc962b"
POST="36c22612419ed867089b042d3ece7b4892f36d850487d67966f5ef4c848057fb"
PATCH="cd1e4bd8ff55b8a2785a8ba7e26b86907552484d14afb8b5c7809aa979d92c5d"
EXTRACT="5dcc5895cce58d85fe31b6d7231b009f9552e09b1d0a285441dd4468ff29b521"
EXTRACTOR="2bad3f2b31dc9b45f8955678e3d9d8edbd60bef7499653d04f1a63211ce48788"
FIXTURE="239a707af490078a75512ac0e5f913e641b525aff2266f990ab94dce75edec3f"
PRIOR_MANIFEST="0c0812a39a485ea7e118cf9a19c05710c9e89532547535857789db70eab0b27e"
PRIOR_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
NEW_MAP="da4efb7f098d76759eea331bfc64f43439801eac5ffdd7959d2d901143b1d524"
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def git(root,*args):return sp.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=90)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix="b02-canopy-source-");cls.root=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.root)],check=True,timeout=90)
        git(cls.root,"checkout","-q","--detach",REF)
        m=(cls.root/"ci/combined36-d04-consumer-draft/manifest.json").read_bytes()
        assert sha(m)==PRIOR_MANIFEST;cls.prior=json.loads(m)["final"]
        cls.prior["DuoReader/LibraryView.swift"]="dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc"
        assert mapsha(cls.prior)==PRIOR_MAP and PRODUCT not in cls.prior
        sp.run([sys.executable,"-I","-B","ci/combined36-purge-filelist-draft/run.py","prepare","--ref",REF],cwd=cls.root,check=True,timeout=180)
        assert {n:sha((cls.root/n).read_bytes()) for n in cls.prior}==cls.prior
        cls.before=(cls.root/PRODUCT).read_text()
        assert sha(cls.before.encode())==PRE
        assert sha((HERE/"canopy-terminal.patch").read_bytes())==PATCH
        paths={x.split(b"\t",2)[2].decode() for x in git(cls.root,"apply","--numstat","-z",str(HERE/"canopy-terminal.patch")).split(b"\0") if x}
        assert paths=={PRODUCT}
        git(cls.root,"apply","--check","--whitespace=error",str(HERE/"canopy-terminal.patch"))
        git(cls.root,"apply","--whitespace=error",str(HERE/"canopy-terminal.patch"))
        cls.after=(cls.root/PRODUCT).read_text()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual_scope_and_reversible(self):
        self.assertEqual(sha(self.after.encode()),POST)
        new={**self.prior,PRODUCT:POST};self.assertEqual(len(new),37);self.assertEqual(mapsha(new),NEW_MAP)
        for path,h in new.items():self.assertEqual(sha((self.root/path).read_bytes()),h)
        git(self.root,"apply","--reverse","--check",str(HERE/"canopy-terminal.patch"))
        git(self.root,"apply","--reverse",str(HERE/"canopy-terminal.patch"))
        try:self.assertEqual(sha((self.root/PRODUCT).read_bytes()),PRE)
        finally:git(self.root,"apply","--whitespace=error",str(HERE/"canopy-terminal.patch"))
        git(self.root,"diff","--check")
    def test_unchanged_input_and_animation_timers(self):
        anchor="private struct CanopyFilm: UIViewRepresentable"
        self.assertEqual(self.before.split(anchor,1)[1],self.after.split(anchor,1)[1])
        for token in ("milliseconds(650)","seconds(4.4)","duration: 0.22","milliseconds(250)",
                      "guard !started, !entryRequested","if !started && !entryRequested { prewarm() }",
                      "started && ready","allowsHitTesting(!started)","enter-library","if !Task.isCancelled { finish() }"):
            self.assertIn(token,self.after)
        old=self.before.split(anchor,1)[0];new=self.after.split(anchor,1)[0]
        self.assertNotIn("failedToPlayToEndTimeNotification",old);self.assertNotIn("item.observe",old)
        for token in ("isOpaque = false","backgroundColor = .clear","screen.videoGravity = .resizeAspect",
                      'Bundle.main.url(forResource: "Genesis", withExtension: "mp4")',"let item = AVPlayerItem(url: url)",
                      "player.isMuted = true","player.allowsExternalPlayback = false",
                      "player.actionAtItemEnd = .pause","player.playImmediately(atRate: 1)"):
            self.assertIn(token,old);self.assertIn(token,new)
    def test_actual_terminal_and_cleanup_paths(self):
        s=self.after
        self.assertEqual(s.count("AVPlayerItem.didPlayToEndTimeNotification"),1)
        self.assertEqual(s.count("AVPlayerItem.failedToPlayToEndTimeNotification"),1)
        self.assertEqual(s.count("object: item, queue: .main"),2)
        self.assertIn("item.observe(\\.status, options: [.initial, .new])",s)
        self.assertIn("guard change.newValue == .failed else { return }",s)
        self.assertEqual(s.count("self?.terminal(token, failed: false)"),2)
        self.assertEqual(s.count("self?.terminal(token, failed: true)"),2)
        terminal=s.split("private func terminal(",1)[1].split("private func releasePlayer()",1)[0]
        self.assertIn('guard playback.consume(token) else { return }',terminal)
        self.assertIn('if failed { ArchiveAudit.record("canopy-decoder-failed") }',terminal)
        self.assertEqual(terminal.count("finished?()"),1)
        self.assertNotIn("enter()",terminal);self.assertNotIn("finish()",terminal)
        self.assertNotIn("screen.player = nil",terminal)
        clear=s.split("private func releasePlayer()",1)[1].split("func stop()",1)[0]
        order=("playback.cancel()","itemStatus?.invalidate()","itemStatus = nil","NotificationCenter.default.removeObserver(observer)",
               "observers.removeAll()","screen.player?.pause()","screen.player = nil")
        indices=[clear.index(x) for x in order];self.assertEqual(indices,sorted(indices))
        self.assertIn("func start() {\n        releasePlayer()\n        let token = playback.begin()",s)
        self.assertIn("func stop() {\n        releasePlayer()\n        finished = nil",s)
    def test_exact_extracted_pure_gate(self):
        self.assertEqual(sha((HERE/"extract_gate.py").read_bytes()),EXTRACTOR)
        self.assertEqual(sha((HERE/"CanopyPlaybackGateChecks.swift").read_bytes()),FIXTURE)
        spec=importlib.util.spec_from_file_location("extract",HERE/"extract_gate.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        data=m.render(self.root/PRODUCT);self.assertEqual(sha(data),EXTRACT)
        self.assertIn(b"guard active == token else { return false }",data)
        self.assertIn(b"active = nil",data)
        self.assertNotIn(b"AVPlayer",data);self.assertNotIn(b"SwiftUI",data)
        f=(HERE/"CanopyPlaybackGateChecks.swift").read_text()
        for token in ("!gate.consume(first)","!gate.consume(cancelled)","!gate.consume(abandoned)","gate.consume(replacement)"):
            self.assertIn(token,f)
    @unittest.skipUnless(shutil.which("swiftc"),"Swift compiler unavailable; actual pure host fixture pending")
    def test_real_pure_swift(self):
        output=Path(self.tmp.name)/"CanopyPlaybackGate.swift"
        sp.run([sys.executable,"-I","-B",str(HERE/"extract_gate.py"),"--source",str(self.root/PRODUCT),"--out",str(output)],check=True)
        binary=Path(self.tmp.name)/"gate-check"
        sp.run(["swiftc",str(output),str(HERE/"CanopyPlaybackGateChecks.swift"),"-o",str(binary)],check=True,timeout=120)
        got=sp.check_output([str(binary)],text=True,timeout=30)
        self.assertEqual(got.splitlines(),["B02_CANOPY_PLAYBACK_GATE_HOST_OK"])
if __name__=="__main__":unittest.main()
