from pathlib import Path
import json
import tempfile
import unittest

from PIL import Image, ImageDraw
from verify_shelf import timeline, verify, STAGES


class ShelfTraceTests(unittest.TestCase):
    def test_recorded_handoff_and_reopen(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "events.tsv"
            opening = ["picked", "opening", "fold-back", "expanding", "reading"]
            names = ["first-update", *STAGES[:4], *opening, "ribbon", "closing", "covered", *STAGES[7:], *opening[:2], "withdraw", *opening[2:]]
            def trace(events, skip_time=False):
                path.write_text("\n".join(
                    f"1\t{i - int(skip_time and name == 'covered')}\t{1000+i}\t{name}"
                    for i, name in enumerate(events)))
                return timeline(path, recording=True)[0]
            times = trace(names)
            self.assertLess(times["reading"], times["reopened"])
            with self.assertRaises(ValueError):
                trace(names, True)
            self.assertLess(times["refold"], times["reexpanding"])
            with self.assertRaises(ValueError):
                trace(["spread-fit" if n == "fold-back" else n for n in names])
            for missing in ("withdraw", "fold-back", "expanding", "ribbon", "closing", "covered", "returned"):
                with self.assertRaises(ValueError):
                    trace([n for n in names if n != missing])
            with self.assertRaises(ValueError):
                trace(names[:-1])

    def test_no_missed_pick_or_mixed_process(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "events.tsv"
            def trace(names, restart=False):
                path.write_text("\n".join(f"{2 if restart and i > 3 else 1}\t{i}\t{1000+i}\t{n}"
                                           for i, n in enumerate(names)))
                return timeline(path)[0]

            regular = list(STAGES)
            regular.insert(3, "first-update")
            self.assertEqual(trace(regular)["picked"], 5)
            regular[3], regular[4] = regular[4], regular[3]
            self.assertEqual(trace(regular)["returned"], 9)
            for missed in regular:
                with self.subTest(missed=missed), self.assertRaises(ValueError):
                    trace([n for n in regular if n != missed])
            with self.assertRaises(ValueError):
                trace(regular, restart=True)
            with self.assertRaises(ValueError):
                trace(regular + ["picked"])


class ShelfSessionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.root = self.folder / "attachments"
        self.root.mkdir()
        stages = list(STAGES)
        stages.insert(3, "first-update")
        (self.folder / "shelf-events.tsv").write_text("\n".join(
            f"123\t{i}\t{1000+i}\t{name}" for i, name in enumerate(stages)))
        (self.folder / "archive-light").write_text("studio test")
        self.frames = {}
        for name, t in [("library-ready", 4.1), ("library-turned", 4.5),
                        ("reading-after-flight", 7.1), ("reading-confirmed", 7.4),
                        ("shelf-after-return", 9.1), ("shelf-before-tap", 9.5),
                        ("shelf-search-result", 10.3)]:
            self.frames[name] = dict(timestamp=1000+t, deviceId="one", deviceName="iPhone Duo",
                                     suggestedHumanReadableName=name+"_0.png", exportedFileName=name+".png")
            self.draw(name)
        self.frames["feedback-flight"] = dict(timestamp=1007.2, deviceId="one", deviceName="iPhone Duo",
            suggestedHumanReadableName="feedback-flight_0.txt", exportedFileName="state.txt")
        (self.root / "state.txt").write_text(
            "source=api status=closed deg=0 size=400x600 axis=none seam=0 inset=0 mode=book anchor=1 pages=1")

    def draw(self, name, empty=False, width=400):
        page = name.startswith("reading-")
        im = Image.new("L", (width, 600), 230 if page else 8)
        draw = ImageDraw.Draw(im)
        draw.rectangle((30, 54, 100, 84), fill=90)
        if not empty:
            x = 205 if name == "library-turned" else 90
            draw.rectangle((x, 165, x + 75, 368), fill=12 if page else 130)
        if not page:
            im = im.convert("RGB")
            draw = ImageDraw.Draw(im)
            draw.rectangle((325, 85, 345, 99), fill="cyan")
            if name == "shelf-search-result":
                draw.rectangle((155, 130, 245, 140), fill="white")
        im.save(self.root / (name + ".png"))

    def check(self, mode="rotated"):
        method = "testSelectAfterRotation" if mode == "rotated" else "testSelectedBookReturnsToShelf"
        attachments = [a for k, a in reversed(self.frames.items()) if mode == "rotated" or k != "library-turned"]
        (self.root / "manifest.json").write_text(json.dumps([{
            "testIdentifier": f"LookupTests/{method}()", "attachments": attachments}]))
        verify(self.folder, mode)
        return json.loads((self.folder / "result.json").read_text())

    def test_early_frame_preserved_and_tap_requires_visible_button(self):
        for name in ("shelf-after-return", "shelf-before-tap"):
            path = self.root / (name + ".png")
            with Image.open(path) as im:
                im.convert("L").save(path)
            if name == "shelf-after-return":
                with self.assertRaisesRegex(ValueError, "earliest return sample"):
                    self.check()
                self.draw(name)
            else:
                with self.assertRaisesRegex(ValueError, "button not visible"):
                    self.check()

    def test_camera_must_stay_put_during_search(self):
        path = self.root / "shelf-search-result.png"
        with Image.open(path) as im:
            ImageDraw.Draw(im).rectangle((150, 210, 270, 350), fill="white")
            im.save(path)
        with self.assertRaisesRegex(ValueError, "camera moved"):
            self.check()

    def test_result_must_follow_action_and_change_pixels(self):
        result = self.frames["shelf-search-result"]
        result["timestamp"] = 1009.8
        with self.assertRaisesRegex(ValueError, "outside app stages"):
            self.check()
        result.update(timestamp=1010.3, exportedFileName="shelf-before-tap.png")
        with self.assertRaisesRegex(ValueError, "no visible search response"):
            self.check()

    def test_same_session(self):
        self.assertEqual(self.check("direct")["captureSeconds"]["reading-after-flight"], 7.1)
        self.assertGreater(self.check()["rotationDifference"], 2)
        self.frames["library-ready"]["timestamp"] = 1006
        with self.assertRaisesRegex(ValueError, "outside app stages"):
            self.check()
        self.assertFalse((self.folder / "result.json").exists())

    def test_first_readable_frame_must_fill_the_active_display(self):
        first = self.root / "reading-after-flight.png"
        with Image.open(first) as im:
            inset = Image.new("L", im.size, 36)
            inset.paste(im.resize((312, 542)), (8, 15))
        inset.save(first)
        with self.assertRaisesRegex(ValueError, "dark border"):
            self.check()
        self.draw("reading-after-flight")
        state = self.root / "state.txt"
        state.write_text(state.read_text().replace("400x600", "320x580"))
        with self.assertRaisesRegex(ValueError, "window does not fill"):
            self.check()
        state.write_text(state.read_text().replace("source=api", "source=fixture"))
        with self.assertRaisesRegex(ValueError, "missing system hinge"):
            self.check()

    def test_wrong_return_or_device(self):
        self.frames["shelf-after-return"]["timestamp"] = 1007
        with self.assertRaisesRegex(ValueError, "outside app stages"):
            self.check()
        self.frames["shelf-after-return"].update(timestamp=1009.1, deviceId="two")
        with self.assertRaisesRegex(ValueError, "mixed devices"):
            self.check()

    def test_reject_unrendered_and_static(self):
        for name, error in (("library-ready", "empty archive"), ("shelf-after-return", "empty archive"),
                            ("reading-after-flight", "blank paper")):
            self.draw(name, empty=True)
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, error):
                self.check()
            self.draw(name)
        self.draw("library-turned", width=500)
        with self.assertRaisesRegex(ValueError, "display size"):
            self.check()
        self.frames["library-turned"]["exportedFileName"] = "library-ready.png"
        with self.assertRaisesRegex(ValueError, "no visible rotation"):
            self.check()
