import math
from pathlib import Path
import re
import unittest

from check import ORDER, check

ID = "F535587C-9FF9-4F0E-B9C2-EBF7C912CAE3"
OPEN = (f"{math.pi} source=api status=open deg=180 size=951x669 axis=vertical "
        "seam=475.5 inset=0 bar=none mode=book anchor=2 pages=1,2 tools=horizontal")
CLOSED = ("0 source=api status=closed deg=0 size=466x678 axis=none "
          "seam=0 inset=0 bar=none mode=book anchor=2 pages=2 tools=horizontal")


def log():
    rows = []
    for i, (name, phase) in enumerate(ORDER, 1):
        row = f"DUO-FOLD {ID} {name} {phase} {i}"
        if phase == "state":
            row += " " + (OPEN if i in (7, 10) else CLOSED)
        rows.append(row)
    return rows


class TestFoldReview(unittest.TestCase):
    def test_complete_is_only_markers(self):
        self.assertIn("pending", check(log()))

    def test_missing_reordered_or_duplicate(self):
        rows = log()
        for i in range(20):
            with self.assertRaises(ValueError):
                check(rows[:i] + rows[i+1:])
            with self.assertRaises(ValueError):
                check(rows[:i] + [rows[i]] + rows[i:])
        rows[6], rows[9] = rows[9], rows[6]
        with self.assertRaises(ValueError):
            check(rows)

    def test_inner_visible_but_wrong_anchor(self):
        for value in ("anchor=1", "anchor=2 anchor=1", "anchor=2 anchor=2", "anchor=20"):
            self.reject(6, "anchor=2", value)

    def test_native_hinge_and_feedback_must_agree(self):
        for k, v in (("source=api", "source=fixture"), ("status=open", "status=closed"),
                     ("axis=vertical", "axis=horizontal"), ("deg=180", "deg=90"),
                     ("deg=180", "deg=nan"), ("seam=475.5", "seam=nan"),
                     ("size=951x669", "size=393x852"), (str(math.pi), "0")):
            self.reject(9, k, v)

    def test_cold_reopen_and_fold_must_be_single_page(self):
        for i in (10, 17, 18):
            self.reject(i, "pages=2", "pages=1,2")
            self.reject(i, "anchor=2", "anchor=1")
            self.reject(i, "mode=book", "mode=atlas")

    def test_sessions_and_clocks(self):
        self.reject(18, ID, "490E2CA0-6387-40D5-B4F4-F818CE386C5B")
        for value in ("17", "0", "inf", "nan"):
            self.reject(17, "state 18 ", f"state {value} ")

    def reject(self, index, old, new):
        rows = log()
        self.assertIn(old, rows[index])
        rows[index] = rows[index].replace(old, new, 1)
        with self.assertRaises(ValueError):
            check(rows)

    def test_candidate_path(self):
        text = Path(__file__).with_name("DuoFoldReviewTests.swift.in").read_text(encoding="utf-8")
        self.assertIn("#if targetEnvironment(simulator) && HAS_XCUI_HINGE && SHELF76 && DUO_FOLD_REVIEW", text)
        self.assertEqual(text.count("thenDragTo:"), 1)
        self.assertEqual(text.count('tap("desk-font")'), 1)
        self.assertEqual(text.count("app.terminate()"), 1)
        self.assertEqual(text.count("app.launch()"), 2)
        self.assertIn("keys.insert(String(kv[0])).inserted", text)
        self.assertIn("雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。", text)
        self.assertIn("XCTUnwrap(XCUIDevice.shared.hinge", text)
        sequence = []
        for line in text.splitlines():
            if 'try signal("' in line:
                sequence.append(tuple(re.findall('"([^"]+)"', line)))
            elif 'try checkpoint("' in line:
                sequence.append((line.split('"')[1], 'state'))
        self.assertEqual(tuple(sequence), ORDER)
        cold = text.split('try signal("cold", "start")')[1]
        before = cold.split("try openBook()")[1].split('try checkpoint("coldInk")')[0]
        for unexpected in ("tool(", "tap(", "readBack22(", "press(", ".swipe"):
            self.assertNotIn(unexpected, before)
        self.assertIn("verifyText(", before)
        self.assertIn('try checkpoint("coldInk")\n        try readBack22()', cold)


if __name__ == "__main__":
    unittest.main()
