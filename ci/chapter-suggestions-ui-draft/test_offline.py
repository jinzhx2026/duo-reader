import hashlib, pathlib, subprocess, unittest
HERE=pathlib.Path(__file__).resolve().parent
REPO=HERE.parents[1]
BASE='1cede001'
FROZEN='32783c9084f9c797e7d42e445ce0e027c87b1001'
def source(path, ref=BASE):
    return subprocess.check_output(['git','-C',str(REPO),'show',f'{ref}:{path}'])
class Checks(unittest.TestCase):
    def test_frozen_helper(self):
        data=(HERE/'ChapterSuggestions.swift').read_bytes()
        self.assertEqual(data,source('ci/chapter-suggestions-draft/ChapterSuggestions.swift',FROZEN))
        self.assertEqual(hashlib.sha256(data).hexdigest(),'6e72849c5d8dd0e43623c5fe0d159c261a73b3be10f1c7ac01e7678a64e19715')
    def test_real_bundled_source_has_no_chapter_metadata(self):
        for f, anchors in {
            'LibraryTexts.swift':['struct LibraryText {','let subjects: [String]','let pages: [String]'],
            'ContinuousReader.swift':['let body = ContinuousText(source.pages)','.onChange(of: visible, initial: true)','updated.visitPrinted(visible, in: edition.body)'],
            'ReadingRecord.swift':['text = pages.joined(separator: "\\n\\n")','chapter: "continuous", revision: "1"'],
            'ReaderScreen.swift':['.onChange(of: window, initial: true)','record.visit(window)'],
        }.items():
            data=source('DuoReader/'+f).decode()
            for anchor in anchors:self.assertIn(anchor,data)
        self.assertNotIn('let chapters:',source('DuoReader/LibraryTexts.swift').decode())
    def test_imported_spine_and_partial_display(self):
        for f, anchors in {
            'ImportedBook.swift':['for id in opf.spine','blocks.append(contentsOf: part.blocks)','let paragraphs: [String]','let prefix = rest.prefix(350)'],
            'PersonalShelf.swift':['shown.height >= min(em, rect.height)','try? await Task.sleep(for: .milliseconds(1400))','source.paragraphs[i].prefix(240)','source.matchesFile(url)','source.capture(i, key: volume.storageKey'],
        }.items():
            data=source('DuoReader/'+f).decode()
            for anchor in anchors:self.assertIn(anchor,data)
    def test_adapter_fail_closed_source(self):
        data=(HERE/'ChapterSuggestionPresentation.swift').read_text()
        for a in ['identity == other.identity && text.utf8.elementsEqual(other.text.utf8)','pending != nil || arrival != .forwardLanding','work.ticket == ticket','work.display == display','foreground && unobscured && landed','Range(range, in: text) != nil','work.arrival == .forwardLanding','oldLast < end - 1','newLast == end - 1','final.lowerBound <= oldLast + 1','suggestions.offer(.explicitRequest','suggestions.refresh(identity: current.identity']:
            self.assertIn(a,data)
        for a in ['UserDefaults','ReadingRecord','.save(','URLSession','FoundationModels','NavigationLink']:
            self.assertNotIn(a,data)
    def test_end_policy_independent_model(self):
        def end(arrival,previous,current,length):
            return (arrival=='forward' and bool(previous) and bool(current)
                    and max(previous)<length-1 and max(current)==length-1
                    and min(current)<=max(previous)+1)
        for mode in ['mount','reflow','seek','backward']:
            self.assertFalse(end(mode,set(range(3)),set(range(3,6)),6))
        self.assertTrue(end('forward',set(range(3)),set(range(3,6)),6))
        self.assertFalse(end('forward',set(),set(range(3,6)),6))
        self.assertFalse(end('forward',set(range(2)),set(range(4,6)),6))
        self.assertFalse(end('forward',set(range(6)),set(range(3,6)),6))
    def test_swift_fixture_has_negative_scenarios(self):
        data=(HERE/'Tests.swift').read_text()
        for a in ['.seek, .reflow, .backward','p.ignore()','p.regenerate','p.interrupt()','p.commit(aborted','foreground: false','unobscured: false','landed: false','Int.max','replaced','different','🙂']:
            self.assertIn(a,data)
if __name__=='__main__': unittest.main(verbosity=2)
