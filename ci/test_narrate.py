"""Offline tests. No weights or network. Run python ci/test_narrate.py."""
import json
import importlib.util
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest
import wave

from narrate import plan, render, RATE


class PlanTests(unittest.TestCase):
    def test_local_override_and_default(self):
        segments = plan([{"text":"学校"}, {"text":"学校", "lang":"ja"}], "zh-Hans")
        self.assertEqual([p.lang for p in segments], ["zh", "ja"])
        self.assertNotEqual(segments[0].key, segments[1].key)

    def test_supported_languages(self):
        for tag in "en-US fr-FR ja ko zh-Hant ar hi pt-BR ru es de".split():
            self.assertEqual(plan([{"text":"A"}], tag)[0].lang, tag.split("-")[0])

    def test_no_guessed_voice(self):
        for tag in [None, "", "zh_", "yue", "zh-yue", "it", "unknown", "en/US"]:
            with self.assertRaises(ValueError):
                plan([{"text":"Hi"}], tag)

    def test_overrides_do_not_modify_print(self):
        rows = [{"text":"4月1日", "spoken":"しがつついたち"}, {"text":"4月1日"}]
        a,b = plan(rows, "ja")
        self.assertEqual(a.text, b.text)
        self.assertNotEqual(a.key, b.key)
        self.assertEqual(b.spoken, b.text)
        self.assertEqual(plan(rows[::-1],"ja")[1].key,a.key)

    def test_long_paragraph(self):
        for tag, sentence in [("zh", "🌊海风吹过栈桥。"), ("ar", "هل تسمع البحر؟ "),
                              ("hi", "पहाड़ पर बर्फ है। "), ("en", "She left at 7:15. ")]:
            full = sentence * 80
            fragments = plan([dict(text=full)], tag)
            self.assertEqual("".join(p.text for p in fragments), full)
            for p in fragments:
                tail = full.encode("utf-16-le")[2*p.offset:].decode("utf-16-le")
                self.assertTrue(tail.startswith(p.text))
                self.assertLessEqual(len(p.text), 100 if tag == "zh" else 220)

    def test_reject_malformed(self):
        for rows in [[], {}, [None], [{}], [{"text":" "}], [{"text":"x", "spokn":"A"}],
                     [{"text":"x"*221}], [{"text":"x","spoken":""}], [{"text":"a","spoken":"x"*221}]]:
            with self.assertRaises(ValueError):
                plan(rows, "en")


@unittest.skipUnless(importlib.util.find_spec("numpy") and shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "Rendering runs in the mixed-book job with NumPy and FFmpeg")
class RenderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest = Path(tmp.name) / "test.m4a"
        self.cache = self.dest.parent / "cache"
        self.calls = []

    def generate(self, passage, path):
        self.calls.append(passage.spoken)
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            tone = (b"\0\x10"*30 + b"\0\xf0"*30)*100
            wav.writeframes(bytes(len(tone)) if passage.spoken == "silent" else tone)

    def test_cache_timing_and_order(self):
        rows = [dict(text="她说。",lang="zh"),dict(text="Hello.",lang="en"),dict(text="她说。",lang="zh")]
        render(plan(rows), self.dest, self.cache, self.generate)
        self.assertCountEqual(self.calls, ["Hello.", "她说。"])
        cues = json.loads(self.dest.with_suffix(".cues.json").read_text())["cues"]
        self.assertEqual([c["text"] for c in cues], [r["text"] for r in rows])
        self.assertEqual([c["start"] for c in cues], [0,16800,33600])
        chapters = json.loads(subprocess.check_output(["ffprobe", "-v","error","-show_chapters",
                                                        "-of","json",str(self.dest)]))["chapters"]
        self.assertEqual(len(chapters),3)
        for cue, chapter in zip(cues,chapters):
            self.assertAlmostEqual(float(chapter["start_time"]),cue["start"]/RATE,places=3)
        rows[1]["spoken"] = "Hello there."
        self.calls.clear()
        render(plan(rows), self.dest, self.cache, self.generate)
        self.assertEqual(self.calls, ["Hello there."])

    def test_silence_preserves_previous_output(self):
        self.dest.write_bytes(b"old")
        with self.assertRaises(ValueError):
            render(plan([dict(text="silent")],"en"), self.dest, self.cache, self.generate)
        self.assertEqual(self.dest.read_bytes(), b"old")
        self.assertEqual(list(self.cache.glob("*.wav")), [])


if __name__ == "__main__":
    unittest.main()
