"""Offline source/route guard tests; no native build, picker or simulator."""
import hashlib
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import picker_prepare as p

ROOT=Path(__file__).resolve().parents[2]
DIRS=("DuoReader","DuoReaderUITests","Config","ci/d09","ci/epub-d09",
      "ci/duo-files-d09","ci/duo-files-picker-draft","ci/format-candidates","ci/start-ab")
FILES=("ci/phone_decode.swift","ci/record_shelf76.py","ci/record_phone_layout.py","ci/original_sample_table.py")
TEST=Path("DuoReaderUITests/FilesRootTests.swift")


def clone_minimal(dest):
    for name in DIRS:
        shutil.copytree(ROOT/name,dest/name)
    for name in FILES:
        target=dest/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/name,target)


def files(root):
    return {str(path.relative_to(root)):hashlib.sha256(path.read_bytes()).hexdigest()
            for path in root.rglob("*") if path.is_file()}


class PickerPrepareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder=tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.base=Path(folder.name)/"baseline"
        cls.candidate=Path(folder.name)/"candidate"
        for root in (cls.base,cls.candidate):clone_minimal(root)
        sp.run([sys.executable,"-I","-B","ci/duo-files-d09/duo_files.py","prepare"],cwd=cls.base,check=True)
        sp.run([sys.executable,"-I","-B","ci/duo-files-picker-draft/picker_prepare.py","prepare"],cwd=cls.candidate,check=True)

    def test_exact_preparation_and_no_other_changed_file(self):
        original=(self.base/TEST).read_text()
        actual=(self.candidate/TEST).read_text()
        self.assertEqual(hashlib.sha256(original.encode()).hexdigest(),p.PREPARED_TEST_SHA)
        self.assertEqual(actual,p.mutate(original))
        self.assertEqual(actual.replace(p.READER_ROOT,"").replace(p.NEW_PICK,p.OLD_PICK),original)
        before,after=files(self.base),files(self.candidate)
        self.assertEqual(set(before),set(after))
        self.assertEqual({name for name in before if before[name]!=after[name]},{str(TEST)})

    def test_donor_selection_hinge_and_actual_callback_route_unchanged(self):
        code=(self.candidate/TEST).read_text()
        self.assertEqual(code.count('root(donor, "save")'),1)
        self.assertEqual(code.count('guard readerRoot(host, stage) else { return }'),1)
        for line in ('XCTAssertFalse(document(donor).firstMatch.exists, "Refuse overwrite")',
                     'XCTAssertEqual(items.count, 1, "Duplicate file candidates")',
                     'mark(stage + "-select")','item.tap()',
                     'returned.waitForExistence(timeout: 45)',
                     'item.waitForNonExistence(timeout: 10)',
                     'nativeHinge.angle = 0','XCTAssertEqual(nativeHinge.angle, 0, accuracy: 0.05)',
                     'XCTAssertEqual(reader.frame.width, 466, accuracy: 2)',
                     'XCTAssertEqual(reader.frame.height, 678, accuracy: 2)',
                     'mark("duo-hinge-remained-closed")','mark("original-text")','mark("listen-enabled")'):
            self.assertIn(line,code)

    def test_semantic_readiness_and_bounded_actions(self):
        code=p.READER_ROOT
        for token in ('element.exists && element.isHittable && element.isEnabled',
                      'let localTitle = !foreignNavigation',
                      '(localNavigation || (localStatic && !locationExists))',
                      'let fileExists = localTitle && item.exists',
                      'guard matches == 1',
                      'if actionable(item) && withinDeadline()',
                      'let hardDeadline = began + 225',
                      'var deadline = began + 80',
                      'ProcessInfo.processInfo.systemUptime < min(deadline, hardDeadline)',
                      'let mayNavigate = !localTitle',
                      '!enteredLocation && actionable(location) && withinDeadline()',
                      '!enteredLocation && actionable(locationButton) && withinDeadline()',
                      '!browsed && !enteredLocation',
                      'if actionable(tab) && withinDeadline()',
                      'else if actionable(browse) && withinDeadline()',
                      'RunLoop.current.run(until: Date().addingTimeInterval(0.25))',
                      'XCTFail(stage + "-system-picker exact file not ready: " + phase)'):
            self.assertIn(token,code)
        for forbidden in ('coordinate(', 'coordinate(with', 'Thread.sleep', 'Task.sleep', 'host.descendants', 'item.tap()'):
            self.assertNotIn(forbidden,code)
        self.assertEqual(code.count('.tap()'),4)
        self.assertEqual(code.count('enteredLocation = true'),2)
        self.assertEqual(code.count('browsed = true'),2)

    def test_source_drift_and_repeat_mutation_rejected(self):
        original=(self.base/TEST).read_bytes()
        with tempfile.TemporaryDirectory() as folder:
            dest=Path(folder);target=dest/TEST;target.parent.mkdir()
            target.write_bytes(original+b"\n")
            with self.assertRaises(RuntimeError):p.apply(dest)
            self.assertEqual(target.read_bytes(),original+b"\n")
            target.write_bytes(original)
            p.apply(dest);changed=target.read_bytes()
            with self.assertRaises(RuntimeError):p.apply(dest)
            self.assertEqual(target.read_bytes(),changed)

    def test_driver_only_replaces_first_prepare_command(self):
        original=(ROOT/"ci/duo-files-d09/run.sh").read_text()
        changed=(ROOT/"ci/duo-files-picker-draft/run.sh").read_text()
        self.assertEqual(changed.replace("ci/duo-files-picker-draft/picker_prepare.py prepare",
                                         "ci/duo-files-d09/duo_files.py prepare"),original)
        sp.run(["bash","-n",str(ROOT/"ci/duo-files-picker-draft/run.sh")],check=True)

if __name__=="__main__":unittest.main()
