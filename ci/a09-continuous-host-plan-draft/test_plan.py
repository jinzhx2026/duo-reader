import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import plan
REPO=Path(sys.argv.pop(1)).resolve();REF='226cae75d6d1144993e5d08d6ae1812d5e6ab1ea'
class Tests(unittest.TestCase):
    def test_exact_formal_and_patch_source(self):
        m,_=plan.check(REPO,REF);self.assertEqual([len(m['targets'][x]) for x in ('DuoReader','BookShare','DuoReaderUITests')],[74,2,16]);self.assertEqual(m['preparedSwiftMapSHA'],'3d216e5ba355dedacd88ac12e01525c62d08a28273bf5780d42bbdfef5b46ea4')
    def test_wrong_ancestor_and_no_combined_substitution(self):
        with self.assertRaises(Exception):plan.check(REPO,'0'*40)
        with self.assertRaises(sp.CalledProcessError):plan.check(REPO,'12420626aeac95ab474eab73bca33363e1ddb399')
    def test_stage_has_only_exact_host_sources(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'host';plan.stage_host(REPO,REF,root);m=plan.load();self.assertEqual({p.name for p in root.iterdir()},{'ContinuousTailAudit.swift','Probe.swift','GraphicsStateProbe.swift'});self.assertEqual(plan.sha((root/'ContinuousTailAudit.swift').read_bytes()),m['candidate'][plan.FOLDER+'/ContinuousTailAudit.swift']);self.assertEqual(plan.sha((root/'GraphicsStateProbe.swift').read_bytes()),m['supplementalProbeSHA'])
            with self.assertRaises(ValueError):plan.stage_host(REPO,REF,root)
    def test_strict_target_filelists_positive_and_adversarial(self):
        m=plan.load();root=Path('/tmp/a09-formal-source');t=m['targets'];target='DuoReader';rows=[str(root/n).encode() for n in t[target]];raw=b'\n'.join(rows)+b'\n';self.assertEqual(plan.verify_records(raw,root,target,t)['required'],74)
        for bad in (b'\n'.join(rows[:-1])+b'\n',raw+rows[0]+b'\n',raw+b'/tmp/other/Product.swift\n',raw+b'/tmp/a09-formal-source/DuoReaderUITests/DraftTests.swift\n',raw+b'/tmp/a09-formal-source/DuoReader/../DuoReader/SpreadReader.swift\n'):
            with self.assertRaises(ValueError):plan.verify_records(bad,root,target,t)
        extra='/tmp/a09-derived/GeneratedAssetSymbols.swift';self.assertEqual(plan.verify_records(raw+extra.encode()+b'\n',root,target,t,[extra])['generated'],1)
        with self.assertRaises(ValueError):plan.verify_records(raw+extra.encode()+b'\n',root,target,t)
if __name__=='__main__':unittest.main()
