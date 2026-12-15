from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import json
import snapshot

from PIL import Image, ImageDraw
from snapshot import BASELINES, SCENES, image_info, verify_sequence


class CaptureChecks(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def frame(self, x, width=400):
        path = self.directory / f"{x}-{width}.png"
        image = Image.new("L", (width, 640), 0)
        if x:
            ImageDraw.Draw(image).rectangle((x, 180, x+70, 400), fill=240)
        image.save(path)
        return path

    def test_native_outer(self):
        for flags in [*BASELINES.values(), SCENES["flip"][0]]:
            self.assertNotIn("-spread", flags)
        self.assertEqual(BASELINES["reader-outer"], ["-nosplash", "-reader"])
        self.assertNotIn("-showcontrols", SCENES["flip"][0])
        self.assertIn("-showcontrols", BASELINES["reader-tools"])

    def test_reject_bad_capture(self):
        with self.assertRaises(ValueError):
            image_info(self.frame(0))
        icon = Image.new("L", (400, 640), 0)
        ImageDraw.Draw(icon).ellipse((350, 40, 376, 66), fill=240)
        icon.save(self.directory / "boot.png")
        with self.assertRaises(ValueError):
            image_info(self.directory / "boot.png")
        path = self.frame(10)
        path.write_bytes(path.read_bytes()[:50])
        with self.assertRaises(OSError):
            image_info(path)

    def test_scripted_samples(self):
        tmp = self.directory / "tmp"
        tmp.mkdir()
        def sim(command, *args, **kwargs):
            if command == "get_app_container":
                return str(self.directory)
            if command == "io":
                n = len(list(self.directory.glob("entrance-*.png")))
                Path(args[-1]).write_bytes(self.frame(40 + n*30).read_bytes())
        def render(_):
            if (tmp / "sample-time").exists():
                (tmp / "sample-ready").write_text((tmp / "sample-time").read_text())

        with patch.object(snapshot, "SHOTS", self.directory), patch.object(
                snapshot, "sim", sim), patch.object(snapshot.time, "sleep", render):
            snapshot.capture("dummy", "entrance", *SCENES["entrance"])
        log = (self.directory / "entrance.jsonl").read_text().splitlines()
        self.assertEqual([json.loads(line)["seconds"] for line in log], SCENES["entrance"][1])
        self.assertTrue(all(json.loads(line)["foreground"] for line in log))

    def test_foreground_is_checked_again_after_capture(self):
        request, ready = self.directory / "request", self.directory / "ready"
        path = self.frame(130)
        for reply in ["0", "foreground:0.5", "inactive:0"]:
            ready.write_text(reply)
            expected = ValueError if reply.startswith("inactive") else TimeoutError
            with patch.object(snapshot.time, "monotonic", side_effect=[0, 13]), \
                    self.assertRaisesRegex(expected, "after capture"):
                snapshot.require_foreground(request, ready, 0, path)
            self.assertEqual(request.read_text(), "foreground:0")

    def test_exit_after_scene_tick_keeps_raw_but_not_manifest_or_next_frame(self):
        tmp = self.directory / "tmp"
        tmp.mkdir()
        shots = []
        def sim(command, *args, **kwargs):
            if command == "get_app_container":
                return str(self.directory)
            if command == "launch":
                (tmp / "archive-ready").touch()
            if command == "io":
                shots.append(Path(args[-1]))
                self.assertEqual((tmp / "sample-ready").read_text(), "0")
                shots[-1].write_bytes(self.frame(135).read_bytes())
            if command == "terminate":
                raise subprocess.TimeoutExpired("simctl", 90)
        def render(_):
            if (tmp / "sample-time").exists():
                (tmp / "scene-ready").write_text("0.0")
                (tmp / "sample-ready").write_text("inactive:0" if shots else "0")

        with patch.object(snapshot, "SHOTS", self.directory), patch.object(
                snapshot, "sim", sim), patch.object(snapshot.time, "sleep", render), \
                patch("builtins.print"), self.assertRaisesRegex(ValueError, "app inactive"):
            snapshot.capture("dummy", "shelfdemo", *SCENES["shelfdemo"])
        self.assertEqual(shots, [self.directory / "shelfdemo-1.png"])
        snapshot.verify_library(shots[0])
        self.assertFalse((self.directory / "shelfdemo.jsonl").exists())

    def test_pose_requires_both_scene_and_host_acknowledgement(self):
        clock, scene = self.directory / "clock", self.directory / "scene"
        clock.write_text("0")
        self.assertFalse(snapshot.sample_confirmed(clock, scene, 0))
        self.assertTrue(snapshot.sample_confirmed(clock, None, 0))
        scene.write_text("0.0")
        self.assertTrue(snapshot.sample_confirmed(clock, scene, 0))
        clock.write_text("1.97")
        for stale in ["0.0", "1.8", "", "nan"]:
            scene.write_text(stale)
            self.assertFalse(snapshot.sample_confirmed(clock, scene, 1.97))
        scene.write_text("1.97")
        self.assertTrue(snapshot.sample_confirmed(clock, scene, 1.97))
        self.assertFalse(snapshot.sample_confirmed(clock, scene, 3.49))

    def test_library_needs_geometry(self):
        path = self.frame(0)
        image = Image.new("L", (400, 640), 0)
        ctx = ImageDraw.Draw(image)
        ctx.rectangle((20, 50, 390, 90), fill=200)
        ctx.rectangle((20, 510, 390, 605), fill=150)
        image.save(path)
        image_info(path)
        with self.assertRaisesRegex(ValueError, "empty archive"):
            snapshot.verify_library(path)
        snapshot.verify_library(self.frame(135))

    def test_shelf_probes_reject_controls_over_empty_background(self):
        # Sample in the real 128 x 128 normalized coordinate space.
        for name, boxes in [
            ("innerprobe-shelf", [(4, 10, 26, 112), (101, 24, 116, 101)]),
            ("innerprobeflat-shelf", [(18, 34, 110, 42), (14, 74, 114, 91)]),
            ("wideprobe-shelf", [(1, 34, 126, 42), (1, 62, 126, 85)]),
        ]:
            with self.subTest(name=name):
                path = self.directory / (name + ".png")
                image = Image.new("L", (512, 512), 2)
                draw = ImageDraw.Draw(image)
                for box in boxes:
                    draw.rectangle(tuple(4 * xy for xy in box), fill=155)
                image.save(path)
                image_info(path)
                with self.assertRaisesRegex(ValueError, "empty archive"):
                    snapshot.verify_library(path, name)
                draw.rectangle((218, 180, 234, 334), fill=114)
                image.save(path)
                snapshot.verify_library(path, name)

    def test_empty_baseline_is_not_listed_in_manifest(self):
        tmp = self.directory / "tmp"
        tmp.mkdir()
        name = "wideprobe-shelf"

        def sim(command, *args, **kwargs):
            if command == "get_app_container":
                return str(self.directory)
            if command == "launch":
                (tmp / "archive-ready").touch()
            if command == "io":
                image = Image.new("L", (512, 512), 2)
                ImageDraw.Draw(image).rectangle((0, 260, 510, 314), fill=170)
                image.save(args[-1])
        with patch.object(snapshot, "SHOTS", self.directory), patch.object(snapshot, "sim", sim), \
                patch.object(snapshot.time, "sleep"), patch("builtins.print"), \
                self.assertRaisesRegex(ValueError, "empty archive"):
            snapshot.capture("dummy", name, BASELINES[name], [])
        self.assertTrue((self.directory / (name + ".png")).is_file())
        self.assertFalse((self.directory / (name + ".jsonl")).exists())

    def test_motion(self):
        a, b, c = map(self.frame, [50, 150, 250])
        self.assertEqual(verify_sequence([a, b, c, b, a]), 3)
        with self.assertRaises(ValueError):
            verify_sequence([a, a, a])
        with self.assertRaises(ValueError):
            verify_sequence([a, b, self.frame(250, 480)])

    def test_both_legs_must_change_and_restore_text(self):
        a, b, c = map(self.frame, [50, 150, 250])
        outward = [a, b, b, b, b, c, c]
        returning = [b, b, b, a]
        self.assertEqual(snapshot.verify_flip(outward + returning), 3)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            snapshot.verify_flip(outward)
        with self.assertRaisesRegex(ValueError, "insufficient visual"):
            snapshot.verify_flip(outward + [c] * 4)
        with self.assertRaisesRegex(ValueError, "unchanged page"):
            snapshot.verify_flip([a, b, c, c, b, a, a, c, b, b, a])
        with self.assertRaisesRegex(ValueError, "restore original"):
            snapshot.verify_flip(outward + [b, b, a, c])

    def test_flip_is_independent_from_library_motion(self):
        with patch.object(snapshot, "capture") as capture:
            snapshot.capture_stage("dummy", "turns")
        capture.assert_called_once_with("dummy", "flip", *SCENES["flip"])

    def test_instrument_check_rejects_motion_outside_dial(self):
        a, b, c = map(self.frame, [50, 150, 250])
        with self.assertRaises(ValueError):
            snapshot.verify_instruments([a, b, c])
        for i, path in enumerate([a, b, c]):
            with Image.open(path) as source:
                frame = source.copy()
            ImageDraw.Draw(frame).rectangle((60 + i*40, 74, 80 + i*40, 98), fill=210)
            frame.save(path)
        self.assertEqual(snapshot.verify_instruments([a, b, c]), 3)

    def test_failed_scene_does_not_discard_later_scenes(self):
        error = TimeoutError("simulator did not reply")
        with patch.object(snapshot, "capture", side_effect=[None, error, None]) as capture, \
                patch.object(snapshot.traceback, "print_exc"), patch("builtins.print"):
            with self.assertRaisesRegex(SystemExit, "Incomplete scenes: open"):
                snapshot.capture_stage("dummy", "motion")
        self.assertEqual([call.args[1] for call in capture.call_args_list],
                         ["orbit", "open", "shelfdemo"])

    def test_c01_light_changes_the_neighbour_and_resets(self):
        def fixture(near, far=0, lingering=0):
            for name in ("retrieve", "control"):
                for i, t in enumerate(SCENES[name][1], 1):
                    lamp = name == "retrieve"
                    active = t in (1.97, 3.49)
                    image = Image.new("L", (400, 640), 30 + (far if lamp else 0))
                    if lamp:
                        ImageDraw.Draw(image).rectangle((160, 350, 180, 400),
                                                        fill=30 + (near if active else lingering))
                    image.save(self.directory / f"{name}-{i}.png")
        with patch.object(snapshot, "SHOTS", self.directory):
            fixture(8)
            snapshot.check_spill()
            for values, message in [((0,), "no visible"), ((8, 5), "distant"), ((8, 0, 8), "residual")]:
                fixture(*values)
                with self.assertRaisesRegex(ValueError, message):
                    snapshot.check_spill()

    def test_failed_retrieval_still_collects_the_light_control(self):
        with patch.object(snapshot, "capture", side_effect=[TimeoutError(), None]) as capture, \
                patch("traceback.print_exc"), patch("builtins.print"):
            with self.assertRaisesRegex(SystemExit, "Incomplete scenes: retrieve"):
                snapshot.capture_stage("dummy", "lighting")
        self.assertEqual([call.args[1] for call in capture.call_args_list], ["retrieve", "control"])

    def test_retry_only_failed_transport(self):
        path = self.directory / "frame.png"
        error = subprocess.TimeoutExpired("simctl", 30)
        with patch.object(snapshot, "sim", side_effect=[error, None]) as sim, \
                patch.object(snapshot.time, "sleep"):
            snapshot.screenshot("dummy", path)
            first, second = sim.call_args_list
            self.assertEqual(first, second)
        with patch.object(snapshot, "sim", side_effect=error), patch.object(snapshot.time, "sleep"):
            with self.assertRaises(subprocess.TimeoutExpired):
                snapshot.screenshot("dummy", path)


if __name__ == "__main__":
    unittest.main()
