import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from grid_transcript import inputs, transcribe_grid
from voice_grid import detected, read_rows, LANGS, MODES, SEEDS, boundary_stats, room_stats


class GridChecks(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        self.log=self.folder/"min32_42.txt"
        self.rows=["TRIAL min32 42 0213"]
        words=["Room 6127.","Room six one two seven.","Room 1301.","Room one three zero one.",
               "Room 0213.","Room zero two one three."]
        for i in range(23):
            lang=LANGS.get(i,"en")
            text="Example." if i<17 else words[i-17]
            self.rows.extend(["SHAPE min32 128 128 30 32","PROFILE .01 .01 .02 .02 .18 0 .01 0",
                              f"NATIVE {i} {lang} COMPUTE 0.3 TIME 1 LENGTH 2 LEAD .1 {text}"])

    def parse(self, lines):
        self.log.write_text("\n".join(lines))
        return read_rows(self.folder,"min32","42")

    def test_grid(self):
        self.assertEqual(self.parse(self.rows)[22]["room"],"0213")

    def test_invalid_pair(self):
        for i,a,b in [(0,"42","917"),(1,"30 32","30 31"),(33,"ja","en"),
                      (-1,"zero","oh"),(-1,"Room","Year")]:
            lines=self.rows.copy()
            lines[i]=lines[i].replace(a,b)
            with self.assertRaises(ValueError):
                self.parse(lines)

    def test_number_formats(self):
        self.assertEqual(detected("Room six one two seven."),"6127")
        self.assertEqual(detected("Room 13-oh-1."),"1301")
        self.assertNotEqual(detected("Room 13-1."),"1301")
        self.assertNotEqual(detected("Room 1627."),"6127")

    def test_ambiguous_numbers_require_review(self):
        for line in ("Room 61 or 27.", "Room 61, then 27.", "6127", "In 61 room 27."):
            self.assertNotEqual(detected(line), "6127")
        self.assertEqual(detected("Our room number was 0123."), "0123")

    def test_extended_grid(self):
        words = ["Room 0213.", "Room zero two one three.", "Room 3784.",
                 "Room three seven eight four.", "Room 7496.", "Room seven four nine six."]
        for i in range(23, 49):
            text = "Another sentence." if i < 43 else words[i-43]
            self.rows.extend(["SHAPE min32 128 128 32 32", "PROFILE .01 .01 .02 .02 .18 0 .01 0",
                              f"NATIVE {i} en COMPUTE 0.3 TIME 1 LENGTH 2 LEAD .1 {text}"])
        rows = self.parse(self.rows)
        self.assertEqual(rows[43]["room"], "0213")
        self.assertEqual(rows[48]["reading"], "digits")
        with self.assertRaises(ValueError):
            self.parse(self.rows[:-3])
        with self.assertRaises(ValueError):
            self.parse([line.replace("7496", "7497") for line in self.rows])

    def test_asr_selection(self):
        for size, rooms in [(23, 36), (49, 72)]:
            for mode in MODES:
                for seed in SEEDS:
                    for i in range(size):
                        (self.folder/f"{mode}_{seed}-{i}.wav").touch()
            self.assertEqual(len(list(inputs(self.folder, False))), size*6)
            selected = list(inputs(self.folder, True))
            self.assertEqual(len(selected), rooms)
            self.assertNotIn((self.folder/"base_42-31.wav", "en"), selected)
        (self.folder/"latent_917-48.wav").unlink()
        with self.assertRaises(ValueError):
            list(inputs(self.folder, False))

    def test_boundary_excludes_padding(self):
        trial = dict(frames=31, padded=32, text="A.", mode="min32",
                     compute=.2, stages={"denoise": .15})
        stats = boundary_stats({"a": trial, "b": trial, "c": dict(trial, frames=32)})
        self.assertEqual(stats[31]["min32"]["prompts"], 1)
        self.assertEqual(stats[32]["min32"]["n"], 1)
        self.assertEqual(stats[33]["min32"], {"n": 0, "prompts": 0})

    def test_duplicate_audio_with_conflicting_review(self):
        row = {"room":"0123", "reading":"digits", "pcm_sha256":"same",
               "small_digits":"0123", "medium.en_digits":"0123"}
        stats = room_stats({"a":row, "b":dict(row, small_digits="123")})["digits"]
        self.assertEqual(stats, dict(unique_clips=1, both_match=0, needs_review=[["a", "b"]]))

    @patch("builtins.print")
    def test_transcription_cache_is_per_language_and_model(self, _):
        for mode in MODES:
            for seed in SEEDS:
                for i in range(23):
                    (self.folder/f"{mode}_{seed}-{i}.wav").write_bytes(b"same")
        (self.folder/"latent_42-17.wav").write_bytes(b"different")
        model = Mock()
        model.transcribe.side_effect = lambda path, **kwargs: ([Mock(text=Path(path).stem)], None)
        full = transcribe_grid(self.folder, "small", model, False)
        self.assertEqual(model.transcribe.call_count, 9)
        self.assertEqual(len(full), 138)
        self.assertEqual(full["base_42-17"], full["min32_42-17"])
        self.assertNotEqual(full["base_42-17"], full["latent_42-17"])
        self.assertNotEqual(full["base_42-10"], full["base_42-11"])
        rooms = transcribe_grid(self.folder, "medium.en", model, True)
        self.assertEqual(model.transcribe.call_count, 11)
        self.assertEqual(len(rooms), 36)
