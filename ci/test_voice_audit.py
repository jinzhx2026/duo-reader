import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave
from voice_audit import audit, playback


class AuditTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.rows = []
        for run, threads in enumerate([2,1,1,2]):
            for i, lang in enumerate(["en-US"]*7 + ["ja","es"]):
                self.rows.append(dict(run=run,index=i,threads=threads,locale=lang,
                                      duration=.1, samples=4410, compute=.05, load=.4))
                with wave.open(str(self.root/f"trial-{run}-{i}.wav"),"wb") as wav:
                    wav.setparams((1,2,44100,0,"NONE","not compressed"))
                    wav.writeframes(bytes(882)+bytes([0,2])*3969)
        self.write()

    def write(self):
        (self.root/"trials.json").write_text(json.dumps(self.rows))

    def test_never_release_from_simulated_data(self):
        result = audit(self.root)
        self.assertFalse(result["release_eligible"])
        self.assertEqual(result["trials"][1]["matching"],9)
        self.assertAlmostEqual(result["trials"][0]["first_with_load"],.46)
        self.assertEqual(result["trials"][0]["ideal_stall"],0)

    def test_delay(self):
        self.rows[1]["compute"] = .4
        self.write()
        self.assertAlmostEqual(audit(self.root)["trials"][0]["ideal_stall"],.3)

    def test_three_clip_limit(self):
        inputs = [dict(duration=1, compute=.1)]*4 + [dict(duration=1,compute=4)]
        result = playback(inputs)
        self.assertAlmostEqual(result["missing"],1.)
        self.assertEqual(result["gaps"],1)

    def test_no_unearned_start(self):
        self.assertAlmostEqual(playback(self.rows[:3])["wait"],.05)
        self.assertEqual(playback(self.rows[:3], head_start=10)["wait"],0)

    def test_refill_limit(self):
        result = playback([dict(duration=1,compute=.1),dict(duration=7,compute=.1),
                           dict(duration=1,compute=7.5)])
        self.assertAlmostEqual(result["missing"],.5)

    def make_player(self):
        rows = ["VOICE_ENV simulator-or-host", "LOAD 2.0"]
        for i in range(7):
            (self.root/f"en-{i}.wav").write_bytes((self.root/f"trial-0-{i}.wav").read_bytes())
            rows += [f"PLAY {i} GAP 0 START {1+.2*i} LENGTH 0.1 TEXT test",
                     f"MEDIA_CLOCK {i} AFTER_REQUEST {1.05+.2*i} OFFSET 0.02 LEAD 0.01 THERMAL 0",
                     f"PLAYER_END {i} ELAPSED 0.1"]
        return self.root/"timing.txt", rows

    def test_player_media_clock(self):
        path, rows = self.make_player()
        path.write_text("\n".join(rows))
        result = audit(self.root, "player")
        self.assertAlmostEqual(result["estimated_extra_wait"], .6)
        self.assertAlmostEqual(result["first_media_crossing"],1.05)
        self.assertFalse(result["release_eligible"])

    def test_player_bad_evidence(self):
        path, rows = self.make_player()
        for bad in [rows[:-1], rows+rows, rows[:2]+rows[5:8]+rows[2:5]+rows[8:],
                    [s.replace("OFFSET 0.02","OFFSET 0.001") for s in rows],
                    [s.replace("ELAPSED 0.1","ELAPSED 0.02") for s in rows]]:
            path.write_text("\n".join(bad))
            with self.assertRaises(ValueError):
                audit(self.root,"player")

    def test_partial(self):
        self.rows.pop()
        self.write()
        with self.assertRaises(ValueError):
            audit(self.root)

    def test_corrupt_timing(self):
        self.rows[0]["compute"] = float('nan')
        self.write()
        with self.assertRaises(ValueError):
            audit(self.root)

    def test_silent(self):
        with wave.open(str(self.root/"trial-0-0.wav"),"wb") as wav:
            wav.setparams((1,2,44100,0,"NONE","not compressed"))
            wav.writeframes(bytes(8820))
        with self.assertRaises(ValueError):
            audit(self.root)

    def test_changed_audio(self):
        with wave.open(str(self.root/"trial-1-0.wav"),"wb") as wav:
            wav.setparams((1,2,44100,0,"NONE","not compressed"))
            wav.writeframes(bytes([0,3])*4410)
        self.assertEqual(audit(self.root)["trials"][1]["matching"],8)

    def opening_fixture(self):
        import shutil
        lines = ["LOAD 0.4", "OPENING_PREPARATION 0.45", "READY_AT_TAP 0.00056 AUDIO 2.6",
                 "IMMEDIATE_TAP 0.44", "SEEK_VALIDATED 1"]
        for i in range(7):
            shutil.copy(self.root/f"trial-0-{i}.wav", self.root/f"en-{i}.wav")
            lines.append(f"PLAY {i} GAP 0 START 1 LENGTH 0.1 TEXT Room 1301.")
        (self.root/"timing.txt").write_text("\n".join(lines))
        records = {f"en-{i}": "Room 1301." for i in range(7)}
        records["en-2"] = "Room 13-1."
        (self.root/"transcript.json").write_text(json.dumps(records))

    def test_opening_review(self):
        self.opening_fixture()
        result = audit(self.root, "opening")
        self.assertEqual([r["clip"] for r in result["digit_review"]], ["en-2"])
        self.assertFalse(result["release_eligible"])
        self.assertEqual(result["seconds"]["ready_at_tap"], .00056)

    def test_duplicate_tap(self):
        self.opening_fixture()
        with (self.root/"timing.txt").open("a") as out:
            out.write("\nIMMEDIATE_TAP 0.5")
        with self.assertRaises(ValueError):
            audit(self.root, "opening")

    def memory_fixture(self):
        import shutil
        rows = ["VOICE_ENV simulator-or-host","LOAD 1","PRIME_SECONDS 2","MEMORY_VALIDATED 2650"]
        for run, count in [(1,7),(2,6),(3,1)]:
            rows.append(f"PCM_READY {run} 0.1")
            for i in range(count):
                name = "seek.wav" if run == 3 else f"en-{i}.wav"
                shutil.copy(self.root/f"trial-0-{i}.wav", self.root/name)
                rows.append(f"BUFFER_QUEUE {run} {i} AT {0.1+i/10} DURATION 0.1 EST_LATE 0")
                if not i:
                    rows.append(f"MEMORY_CLOCK {run} TAP 0.15 OPEN {2.15 if run==2 else .15} LEAD .01 THERMAL 0")
                rows.append(f"BUFFER_DONE {run} {i} {10+i/10}")
            rows.append(f"MEMORY_END {run} {count} ELAPSED {count/10} AUDIO {count/10}")
        return "\n".join(rows)

    def test_memory(self):
        (self.root/"timing.txt").write_text(self.memory_fixture())
        result = audit(self.root,"memory")
        self.assertEqual(result["trials"]["prepared"]["clock_after_open"],2.15)
        self.assertFalse(result["release_eligible"])

    def test_incomplete_memory(self):
        data = self.memory_fixture()
        for a,b in [("BUFFER_DONE 2 3","BUFFER_DONE 2 4"), ("OPEN 2.15","OPEN 0.15"),
                    ("EST_LATE 0","EST_LATE nan"), ("PCM_READY 3","SKIPPED 3")]:
            (self.root/"timing.txt").write_text(data.replace(a,b))
            with self.assertRaises(ValueError):
                audit(self.root,"memory")

    def stage_fixture(self):
        rows = [self.memory_fixture(), "VOICE_STAGE 1 1 1.01 1.02 1.06",
                "VOICE_STAGE 2 5 5.01 7 7.01","VOICE_STAGE 3 10 10 10.01 10.02"]
        for start,count in [(1,7),(5,6),(10,1)]:
            for i in range(count):
                t = start + i/10
                rows.append(f"VOICE_INFERENCE {t+.015} {t+.08} 9000")
        return "\n".join(rows)

    def test_stage_overlap(self):
        (self.root/"timing.txt").write_text(self.stage_fixture())
        trials = audit(self.root,"stages")["trials"]
        self.assertAlmostEqual(trials["immediate"]["overlap"],.04)
        self.assertAlmostEqual(trials["immediate"]["dispatch_after_both"],.02)
        self.assertAlmostEqual(trials["prepared"]["dispatch_after_both"],.09)
        self.assertAlmostEqual(trials["seek"]["callback_to_clock"],.05)

    def test_inconsistent_stages(self):
        data = self.stage_fixture()
        for a,b in [("VOICE_STAGE 2","SKIP 2"),("1.06","nan"),("1.08 9000","2.0 9000"),
                    ("VOICE_INFERENCE 10.","SKIP 10."),("7 7.01","6 6.01")]:
            (self.root/"timing.txt").write_text(data.replace(a,b))
            with self.assertRaises(ValueError):
                audit(self.root,"stages")

if __name__ == "__main__":
    unittest.main()
