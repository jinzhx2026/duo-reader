from pathlib import Path
import tempfile
import unittest

from verify_shelf import events, STAGES


class ShelfTraceTests(unittest.TestCase):
    def test_no_missed_pick_or_mixed_process(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "events.tsv"
            def trace(names, restart=False):
                path.write_text("\n".join(f"{2 if restart and i > 3 else 1}\t{i}\t{1000+i}\t{n}"
                                           for i, n in enumerate(names)))
                return events(path)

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
