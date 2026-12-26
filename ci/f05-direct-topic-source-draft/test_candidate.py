"""Exact combined36-to-37 source checks. Swift runtime is separate."""
import hashlib,os,shutil,subprocess as sp,tempfile,unittest
from pathlib import Path
import prepare as p
REPO=Path.cwd().resolve();REF=p.git(REPO,'rev-parse','HEAD').decode().strip()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.before,cls.deps=p.overlay(REPO,REF);cls.after,cls.afterdeps=p.render(REPO,REF)
    def test_exact_two_product_paths_and_comparison_unchanged(self):
        self.assertEqual(len(self.before),36);self.assertEqual(len(self.after),37);self.assertEqual({n for n in self.after if n not in self.before or self.after[n]!=self.before[n]},{p.STAR,p.HELPER})
        self.assertEqual(p.sha(self.before[p.STAR]),p.STAR_PRE);self.assertEqual(p.sha(self.after[p.STAR]),p.STAR_POST)
        self.assertEqual(self.deps,self.afterdeps)
        self.assertEqual(self.before[p.STAR].split(b'    private func pairedSources(',1)[1].split(b'private struct TopicDirectory:',1)[0], self.after[p.STAR].split(b'    private func pairedSources(',1)[1].split(b'// Only book identity',1)[0])
    def test_read_only_semantic_selection_and_fresh_check(self):
        s=self.after[p.STAR].decode();sheet=s.split('.sheet(item: $topicSourceChoice',1)[1].split('.sheet(item: $editing)',1)[0]
        self.assertIn('request.resolve(address, in: graph.topics[selection], root: topicFilter)',sheet);self.assertIn('offset = next',sheet);self.assertIn('topicSourceRecheck = UUID()',sheet);self.assertIn('topicSourceCheckScheduled = true',sheet)
        for forbidden in ('open(','save(','refresh(','enterGroup(','trail.','selection =','record.','UserDefaults','ReadingDestination'):
            self.assertNotIn(forbidden,sheet)
        # The chooser has no quote or raw record, and selected imported quote
        # still uses the unchanged exact source gate with fresh view identity.
        chooser=s.split('private struct AtlasTopicSources: View {',1)[1].split('private struct TopicDirectory:',1)[0]
        self.assertIn('ForEach(route.books)',chooser);self.assertIn('ForEach(book.entries)',chooser);self.assertIn('choose(entry.address)',chooser);self.assertIn('Text(entry.label)',chooser)
        for forbidden in ('quote','original','sourceTitle','ReadingRecord','UserDefaults','open(','save('):self.assertNotIn(forbidden,chooser)
        evidence=s.split('@ViewBuilder private func topicEvidence',1)[1].split('private func pairedSources',1)[0]
        self.assertIn('checkedTopic(topic.name, [hit]) {',evidence);self.assertIn('.id(topicSourceRecheck)',evidence)
        self.assertLess(evidence.index('checkedTopic(topic.name, [hit]) {'),evidence.index('Text(quote)'))
        self.assertEqual(p.sha(self.deps['DuoReader/AtlasTopicCheck.swift']),p.DEPENDENCIES['DuoReader/AtlasTopicCheck.swift'])
    def test_exact_prepare_and_tamper_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d).resolve()/'out';m=p.prepare(REPO,REF,out);self.assertEqual(set(m['changed']),{p.STAR,p.HELPER});self.assertEqual(len(m['f05Overlay37']),37)
            self.assertEqual({str(x.relative_to(out)) for x in out.rglob('*') if x.is_file()},{p.STAR,p.HELPER,'manifest.json'})
            self.assertEqual(p.sha((out/p.HELPER).read_bytes()),p.HELPER_SHA)
            with self.assertRaises(ValueError):p.prepare(REPO,REF,out)
        with self.assertRaises(ValueError):p.transform(self.before[p.STAR]+b'\n',p.local('topic-source.patch',p.PATCH_SHA))
        with self.assertRaises(ValueError):p.transform(self.before[p.STAR],p.local('topic-source.patch',p.PATCH_SHA)+b'\n')
    @unittest.skipUnless(shutil.which('swiftc'),'Swift compiler unavailable in source-only environment')
    def test_actual_pure_swift_route_fixture(self):
        p.fixture(REPO,REF,shutil.which('swiftc'))
if __name__=='__main__':unittest.main()
