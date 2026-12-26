import json,os,sys,tempfile,time,unittest,uuid
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import revision as r
import generated as g
REPO=Path.cwd().resolve()
class Revision(unittest.TestCase):
    def setup_actual_files(self,root,l):
        build=root/'build';out=root/'out';manifest=l.prep.prepare(REPO,build);out.mkdir(mode=0o700);l.write_json(out/'source-manifest.json',manifest)
        l.event(out,'device-created',udid=str(uuid.uuid4()).upper(),name='DuoKnowledge-'+str(uuid.uuid4()))
        p=g.load(REPO);audit=p.load_audit(REPO)
        for path,value in audit.EXPECTED.items():(build/path).write_bytes(audit.canonical(value))
        pbx=build/'DuoReader.xcodeproj';pbx.mkdir();(pbx/'project.pbxproj').write_text('INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = "Config/Share.plist";\n')
        return build,out,manifest
    def test_old_collision_new_real_event_and_binding(self):
        state,comp,raw=r.bound(REPO);l=r.compile_lifecycle(REPO)
        old=comp.compile_evidence_lifecycle(REPO)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);kwargs=dict(udid=str(uuid.uuid4()).upper(),name='DuoKnowledge-'+str(uuid.uuid4()))
            with self.assertRaises(TypeError):old.event(root,'device-created',**kwargs)
            self.assertFalse((root/'events.jsonl').exists())
            l.event(root,'device-created',**kwargs);self.assertEqual(json.loads((root/'events.jsonl').read_text())['name'],kwargs['name'])
        self.assertEqual(state.integration_identity()['schema'],'K2-STATE-2')
        self.assertEqual(state.integration_identity()['lifecycleDiagnosticSHA256'],r.POST)
        self.assertEqual(r.sha(raw),r.POST)
        self.assertEqual(comp.evidence.integration_identity(),state.integration_identity())
        self.assertEqual(r.base(REPO)[0].integration_identity()['schema'],'K2-STATE-1')
        # State host, test route, recorder, and cleanup all remain exact.
        before=comp.render_lifecycle(REPO).decode();after=raw.decode();a='        paths,exes,plan,pins=prep.artifacts(build)'
        self.assertEqual(before.split(a,1)[1],after.split(a,1)[1]);self.assertEqual(before.count('sp.run(args,'),after.count('sp.run(args,'))
    def test_strict_generated_pre_post_replay_and_negatives(self):
        l=r.compile_lifecycle(REPO)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();build,out,m=self.setup_actual_files(root,l)
            with self.assertRaises(ValueError):l.prep.check_manifest(build,m)
            b=g.capture(REPO,build,out,m,l.prep,g.PRE);a=g.capture(REPO,build,out,m,l.prep,g.POST,b)
            rows=[b['created'],dict(event='record-request',epoch=time.time()+1)]
            self.assertEqual(g.replay(REPO,out,rows)['scope'],'exact-generated-plist-source-audit')
            with self.assertRaises(FileExistsError):g.capture(REPO,build,out,m,l.prep,g.POST,b)
            extra=build/'Config/unexpected.plist';extra.write_text('bad')
            with self.assertRaisesRegex(ValueError,'unexpected formal generated scope'):g.source_scope(build,m,l.prep,g.load(REPO),True)
            extra.unlink();p=build/'Config/Reader.plist';p.write_bytes(p.read_bytes()+b'\n')
            with self.assertRaisesRegex(ValueError,'raw hash'):g.capture(REPO,build,out,m,l.prep,g.POST,b)
            saved=(out/g.POST).read_bytes();value=json.loads(saved);value['sourceManifestSHA256']='0'*64;(out/g.POST).write_bytes(g.canonical(value))
            with self.assertRaisesRegex(ValueError,'stage identity'):g.replay(REPO,out,rows)
            (out/g.POST).write_bytes(saved)
            with self.assertRaisesRegex(ValueError,'not before'):g.replay(REPO,out,[rows[0],dict(event='record-request',epoch=b['created']['epoch'])])
    def test_full_revised_state_and_original_metadata_synthetic_only(self):
        # Reuse the exact old synthetic fixture builder, never native data.
        # Replace only its final assertions, not the generated state/PTS rows.
        old=REPO/'ci/knowledge-two-files-state-evidence-draft/test_state_evidence.py'
        raw=old.read_bytes();self.assertEqual(r.sha(raw),'0d452cfcafe592deff8a0cb5dcff26a2dedf823d3a981a486346afa9d1b494ac')
        state,comp,_=r.bound(REPO)
        text=raw.decode();start='REPO=Path(sys.argv.pop(1)).resolve()';end='\nclass Offline('
        intro=text.index(start);finish=text.index(end,intro)
        text=text[:intro]+text[finish:]
        text=text.replace('import compose\nimport state_evidence as e\n','')
        tail='        res=compose.evaluate_with_state(REPO,self.out,commit=commit,expected_udid=phone["udid"],original_gate_path=ORIGINAL)'
        self.assertEqual(text.count(tail),1)
        text=text[:text.index(tail)]+'''        return commit,phone,events
'''
        ns=dict(__name__='k2_synthetic_revision_fixture',REPO=REPO,ORIGINAL=REPO/comp.ORIGINAL,compose=comp,e=state)
        exec(compile(text,str(old),'exec'),ns)
        fixture=ns['Offline']('test_original_wrapper_synthetic_metadata_only')
        self.addCleanup(fixture.doCleanups);fixture.setUp();commit,phone,events=fixture.test_original_wrapper_synthetic_metadata_only()
        primitives=g.load(REPO);audit=primitives.load_audit(REPO);created=events[0]
        plists={p:primitives.blob(audit.canonical(v)) for p,v in audit.EXPECTED.items()}
        pbx=primitives.blob(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist;')
        source_sha=r.sha((fixture.out/'source-manifest.json').read_bytes())
        for i,name in enumerate((g.PRE,g.POST),1):
            value=dict(version=g.FORMAT,stage=g.STAGES[name],sourceManifestSHA256=source_sha,projectSpecSHA256=primitives.SPEC,created=created,stageEpoch=created['epoch']+i*.1,plists=plists,pbx=pbx)
            (fixture.out/name).write_bytes(g.canonical(value))
        result=r.evaluate(REPO,fixture.out,commit=commit,expected_udid=phone['udid'])
        self.assertEqual(result['stateSnapshotReplay']['stateSnapshots'],7);self.assertEqual(result['stateSnapshotReplay']['checkpoints'],13)
        self.assertEqual(result['nativeVisualAcceptance'],'not-evaluated');self.assertEqual(result['receipt'],'not-created')
        self.assertEqual(result['generatedPlistAudit']['scope'],'exact-generated-plist-source-audit')
        (fixture.out/g.POST).unlink()
        with self.assertRaises(FileNotFoundError):r.evaluate(REPO,fixture.out,commit=commit,expected_udid=phone['udid'])
    def test_build_flow_captures_before_and_after_actual_command_boundaries(self):
        l=r.compile_lifecycle(REPO)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();build=root/'build';out=root/'out';calls=[];u=str(uuid.uuid4()).upper();name='DuoKnowledge-'+str(uuid.uuid4())
            class Device:
                udid=u
                def __init__(self):self.name=name
                def create(self):return u
                def cleanup(self):calls.append('cleanup');return dict(cleanupConfirmed=True,created=True,udid=u)
            def cmd(args,*args2,**kwargs):return 'Xcode 27.3\nBuild version 27C47' if args[0]=='xcodebuild' else '27.3'
            real_run=l.sp.run
            def run(args,**kwargs):
                if args[0] not in ("xcodegen","xcodebuild"):return real_run(args,**kwargs)
                calls.append(args[0]);
                if len(calls)==3:
                    primitives=g.load(REPO);audit=primitives.load_audit(REPO)
                    for p,v in audit.EXPECTED.items():(build/p).write_bytes(audit.canonical(v))
                    (build/'DuoReader.xcodeproj').mkdir();(build/'DuoReader.xcodeproj/project.pbxproj').write_text('INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;')
                if len(calls)==4:self.assertTrue((out/g.PRE).exists());self.assertFalse((out/g.POST).exists())
            def artifacts(*args):self.assertTrue((out/g.POST).exists());raise RuntimeError('stop before native artifacts')
            with patch.object(l.os,'uname',return_value=SimpleNamespace(sysname='Darwin')),patch.object(l.platform,'machine',return_value='arm64'),patch.object(l,'cmd',side_effect=cmd),patch.object(l,'Device',Device),patch.object(l.sp,'run',side_effect=run),patch.object(l.prep,'artifacts',side_effect=artifacts):
                with self.assertRaisesRegex(RuntimeError,'stop before native artifacts'):l.diagnostic(REPO,build,out)
            self.assertEqual(calls,['xcodegen']*3+['xcodebuild']*3+['cleanup']);self.assertTrue(json.loads((out/'cleanup.json').read_text())['cleanupConfirmed'])
            self.assertEqual(json.loads((out/'events.jsonl').read_text())['event'],'device-created')
if __name__=='__main__':unittest.main()
