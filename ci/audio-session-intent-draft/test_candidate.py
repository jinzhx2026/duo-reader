"""Exact patch and wiring checks, no native audio. Swift reducer test is separate."""
import hashlib
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

BASE="57f582902fd2cf013a4f8a1d56a5b3ccb7a03a2b"
PINS={
 "ReadingLamp.swift":"7fd40985ed3d7077ba3e5e516c9c8b04387c734344ec81cf644471e23bd7add0",
 "ImportListening.swift":"f18687b075f020c3e559ecb08bac828bd76d7ac597aa5bd6a9f50df39e4cd5cd",
 "StudioPlayer.swift":"d7e60b73a80057e905f35845a0a2eb19c9b9d3abfeee80433d9d0d0af4db153f",
 "LocalNarrator.swift":"a40b42aabcba949c06309ffd93833c30bc9e7cce7e2ede75417cc4f94998e29b",
 "ParallelReading.swift":"eeb92ecf43d6c8b86b65779dcd2b5852b08519db74929b004bf29b2d594461fd",
}
DRAFT=Path(__file__).resolve().parent
def git(repo,*args,**kw):return sp.check_output(["git","-C",str(repo),*args],**kw)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
        d=cls.root/"DuoReader";d.mkdir()
        for name,sha in PINS.items():
            raw=git(REPO,"show",BASE+":DuoReader/"+name)
            assert hashlib.sha256(raw).hexdigest()==sha,name
            (d/name).write_bytes(raw)
        patch=DRAFT/"listening-intent.patch"
        sp.run(["git","apply","--check",str(patch)],cwd=cls.root,check=True)
        sp.run(["git","apply",str(patch)],cwd=cls.root,check=True)
        cls.src={p.name:p.read_text() for p in d.iterdir()}
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_scope_and_local_assets(self):
        patch=(DRAFT/"listening-intent.patch").read_text()
        paths=re.findall(r"(?m)^diff --git a/DuoReader/(.+) b/DuoReader/\1$",patch)
        self.assertEqual(set(paths),{"ReadingLamp.swift","ImportListening.swift","StudioPlayer.swift","ParallelReading.swift","ListeningIntent.swift"})
        self.assertEqual(len(paths),5)
        self.assertEqual(hashlib.sha256((self.root/"DuoReader/LocalNarrator.swift").read_bytes()).hexdigest(),PINS["LocalNarrator.swift"])
        self.assertIn("guard assets.isComplete",self.src["LocalNarrator.swift"])
        self.assertNotIn("URLSession",patch)
    def test_zero_volume_actual_gate(self):
        src=self.src["ReadingLamp.swift"]
        self.assertIn("try session.setCategory(.playback, mode: .spokenAudio)",src)
        self.assertIn("guard session.outputVolume == 0 else { return true }",src)
        self.assertIn("let ticket = volumeIntent.arm()",src)
        self.assertIn("self.volumeIntent.consume(ticket,",src)
        self.assertIn("guard lines.indices.contains(index), readyForMedia() else { return }",src)
        self.assertLess(src.index("volumeIntent.cancel()"),src.index("volumeObservation?.invalidate()",src.index("private func releaseMedia")))
        self.assertNotRegex(src,r"outputVolume\s*=(?!=)")
    def test_stop_cancels_pending_transfer(self):
        src=self.src["ReadingLamp.swift"]
        self.assertIn("transfer?.cancelResume()",src)
        self.assertIn("requestedStart = true\n        voice.stop()",src)
        self.assertIn("Button { stopForExit(); close() } label:",src)
        self.assertIn("if phase == .background { stopForExit() }",src)
        self.assertIn(".onDisappear { stopForExit() }",src)
        self.assertIn("if transfer?.resume == true { stopForExit() }",src)
        self.assertIn("if pending.resume && !settings && !parallel && phase == .active",src)
        self.assertIn("if pending.backward { voice.move(to: text.lines.count - 1) }",src)
        self.assertIn("transfer = LampPageTransfer(backward: step < 0, resume: resume)",src)
    def test_route_and_interrupt(self):
        for name in ("ReadingLamp.swift","ImportListening.swift","ParallelReading.swift"):
            src=self.src[name]
            self.assertIn("AVAudioSession.routeChangeNotification",src)
            self.assertIn("AVAudioSession.RouteChangeReason.oldDeviceUnavailable.rawValue",src)
            self.assertIn("AVAudioSession.InterruptionType.began.rawValue",src)
            self.assertNotIn("AVAudioSession.InterruptionType.ended",src)
            self.assertNotIn("shouldResume",src)
    def test_import_late_load_and_explicit_replay(self):
        src=self.src["ImportListening.swift"]
        self.assertIn("startIntent.beginLoad()",src)
        self.assertIn("startIntent.finishLoad()",src)
        self.assertIn("guard startIntent.consume(visible: phase == .active)",src)
        self.assertIn("private func suspendPlayback() {\n        startIntent.cancel()\n        voice.stop()",src)
        self.assertIn("private func toggle(_ book: ImportedBook) {\n        startIntent.cancel()",src)
        self.assertNotIn("pendingStart",src)
    def test_studio_resume_and_source(self):
        src=self.src["StudioPlayer.swift"]
        self.assertIn("StudioResumePosition.saved(current: player?.currentTime, duration: player?.duration,",src)
        self.assertNotIn("player.isPlaying { savedTime",src)
        self.assertIn("stop(reset: true)\n        action?(success)",src)
        self.assertIn("fallbackFromRecording: fallback",self.src["ImportListening.swift"])
        self.assertIn("系统语音（未使用录音）",self.src["ReadingLamp.swift"])
        self.assertIn("朗读路径：本机整页录音",self.src["ReadingLamp.swift"])
    @unittest.skipUnless(shutil.which("swiftc"),"Swift compiler unavailable on this authoring host; pure Swift executable not run")
    def test_actual_portable_swift_reducer(self):
        binary=self.root/"intent-check"
        sp.run(["swiftc",str(self.root/"DuoReader/ListeningIntent.swift"),str(DRAFT/"IntentCheck.swift"),"-o",str(binary)],check=True,timeout=90)
        sp.run([str(binary)],check=True,timeout=15)
if __name__=="__main__":
    REPO=Path(sys.argv.pop(1)).resolve();unittest.main()
