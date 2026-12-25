import unittest
import check
import rebase_copy as r


class CopyRebaseTests(unittest.TestCase):
    def setUp(self):
        self.before = b'let types = [.plainText]\n' + r.OLD + b'next\n'
        self.after = self.before.replace(b'[.plainText]', b'[.plainText, .pdf]')
        self.index = b'index ' + r.git_blob_id(self.before)[:7] + b'..' + r.git_blob_id(self.after)[:7] + b' 100644\n'
        self.head = b'diff --git a/other b/other\nother untouched\n'
        self.tail = b'\ndiff --git a/third b/third\nthird untouched\n'
        self.hunk = b'--- a/DuoReader/PersonalShelf.swift\n+++ b/DuoReader/PersonalShelf.swift\n@@ -1,3 +1,3 @@\n-let types = [.plainText]\n+let types = [.plainText, .pdf]\n ' + r.OLD + b' next\n'
        self.patch = self.head + r.HEADER + self.index + self.hunk + self.tail

    def run_patch(self, patch=None, before=None, after=None):
        return r.adapt_patch(patch if patch is not None else self.patch,
                             before if before is not None else self.before,
                             after if after is not None else self.after)

    def test_only_picker_context_and_index_change(self):
        index = b'index ' + r.git_blob_id(r.copy_picker(self.before))[:7] + b'..' + r.git_blob_id(r.copy_picker(self.after))[:7] + b' 100644\n'
        expected = self.head + r.HEADER + index + self.hunk.replace(r.OLD, r.NEW) + self.tail
        self.assertEqual(self.run_patch(), expected)
        self.assertEqual(self.run_patch(), self.run_patch())

    def test_must_be_exactly_one_picker(self):
        for body in (b'missing', self.before + r.OLD, self.before + r.NEW, r.copy_picker(self.before)):
            with self.subTest(body=body), self.assertRaisesRegex(check.Drift, 'picker line drift'):
                r.copy_picker(body)

    def test_missing_or_duplicate_section_rejected(self):
        for p in (self.patch.replace(r.HEADER, b''), self.patch + r.HEADER):
            with self.subTest(p=p), self.assertRaisesRegex(check.Drift, 'section'):
                self.run_patch(p)

    def test_changed_context_rejected(self):
        for p in (self.patch.replace(r.OLD, r.NEW), self.patch.replace(b' ' + r.OLD, b'-' + r.OLD),
                  self.patch.replace(b' ' + r.OLD, b' ' + r.OLD + b' ' + r.OLD)):
            with self.subTest(p=p), self.assertRaisesRegex(check.Drift, 'context'):
                self.run_patch(p)

    def test_changed_index_rejected(self):
        with self.assertRaisesRegex(check.Drift, 'index'):
            self.run_patch(self.patch.replace(self.index, b'index 0000000..0000000 100644\n'))

    def test_changed_candidate_postimage_rejected(self):
        with self.assertRaisesRegex(check.Drift, 'index'):
            self.run_patch(after=self.after + b'extra drift')


if __name__ == '__main__':
    unittest.main()
