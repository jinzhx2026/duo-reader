"""Offline source-bound case model; not an XCTest run or Swift compilation."""
from pathlib import Path
import unittest


SOURCE = Path(__file__).with_name("FilesCancelTests.swift").read_text()
READER_ROOT = SOURCE.split("    private func readerRoot(", 1)[1].split(
    "\n    private func document(", 1)[0]


def model_ready(local_navigation, browse_navigation, static_root, exact_count, hittable, enabled):
    # These exact expressions are checked against the Swift implementation
    # below. The table is an offline model of the gating logic, not native UI.
    candidate = local_navigation or (not browse_navigation and static_root)
    return candidate and exact_count == 1 and hittable and enabled


class CancelPickerGateTests(unittest.TestCase):
    def test_source_binding_and_no_file_tap_in_navigation(self):
        self.assertIn(
            "let rootCandidate = localNavigation || (!browseNavigation && atRoot(host, timeout: 0))",
            READER_ROOT)
        self.assertIn("let fileExists = rootCandidate && item.exists", READER_ROOT)
        self.assertIn("let matches = items.count", READER_ROOT)
        self.assertIn("if matches != 1 {", READER_ROOT)
        self.assertIn("if item.isHittable && item.isEnabled {", READER_ROOT)
        self.assertLess(READER_ROOT.index("if matches != 1 {"),
                        READER_ROOT.index('mark(stage + "-root")'))
        self.assertLess(READER_ROOT.index("if item.isHittable && item.isEnabled {"),
                        READER_ROOT.index('mark(stage + "-root")'))
        self.assertEqual(READER_ROOT.count("return true"), 1)
        self.assertNotIn("item.tap()", READER_ROOT)
        self.assertNotIn("tap(item,", READER_ROOT)
        self.assertIn("let mayNavigate = !localNavigation || browseNavigation", READER_ROOT)
        self.assertIn("!fileExists && mayNavigate && !enteredLocation && actionable(location)",
                      READER_ROOT)
        self.assertIn("location.tap()", READER_ROOT)
        self.assertIn("min(deadline, hardDeadline)", READER_ROOT)

    def test_true_local_root_requires_exact_actionable_file(self):
        self.assertTrue(model_ready(True, False, True, 1, True, True))
        self.assertTrue(model_ready(True, False, False, 1, True, True))
        # Remote root can genuinely expose a static title only.
        self.assertTrue(model_ready(False, False, True, 1, True, True))
        for count, hit, enabled in ((0, False, False), (2, True, True),
                                    (1, False, True), (1, True, False)):
            self.assertFalse(model_ready(True, False, True, count, hit, enabled))

    def test_browse_overview_static_location_is_not_root_ready(self):
        # The observed second-cancellation shape: Browse nav title and a
        # plain On My iPhone location row, with no exact document in the view.
        self.assertFalse(model_ready(False, True, True, 0, False, False))
        # Even an AX-stale actionable document cannot establish local root
        # through an overview's location-label fallback.
        self.assertFalse(model_ready(False, True, True, 1, True, True))
        # No Browse title exposed, but the static location row alone is
        # still insufficient in an empty or loading root.
        self.assertFalse(model_ready(False, False, True, 0, False, False))

    def test_original_cancel_semantics_still_present(self):
        self.assertIn("for attempt in 1...2", SOURCE)
        self.assertIn('guard readerRoot(reader, "cancel-\\(attempt)") else { return }',
                      SOURCE)
        self.assertIn('ready(item, "cancel-file-\\(attempt)", timeout: 60)', SOURCE)
        self.assertIn("XCTAssertEqual(document(reader).count, 1)", SOURCE)
        self.assertIn('if attempt == 2 {\n                tap(item, "cancel-select-without-open")',
                      SOURCE)
        self.assertEqual(SOURCE.count("tap(item,"), 1)
        self.assertNotIn("tap(confirm", SOURCE)
        self.assertIn('ready(confirm, "cancel-confirm-visible", timeout: 35)', SOURCE)
        self.assertIn('tap(close, "cancel-press-\\(attempt)")', SOURCE)
        self.assertIn("XCTAssertEqual(count.label, emptyCount)", SOURCE)
        self.assertIn("XCTAssertFalse(owned.exists)", SOURCE)
        self.assertIn('mark("cancel-no-import")', SOURCE)


if __name__ == "__main__":
    unittest.main()
