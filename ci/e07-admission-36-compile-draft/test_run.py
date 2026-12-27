"""Offline actual source and mocked compiler boundaries only."""
import contextlib,importlib.util,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE='226cae75d6d1144993e5d08d6ae1812d5e6ab1ea';DIR='ci/e07-admission-36-compile-draft'
def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def git(root,*a):return sp.check_output(['git','-C',str(root),*a],timeout=120)
class Tests(unittest.TestCase):
    def test_exact_source_and_two_real_fixture_inputs_strict_proxy(self):
        with tempfile.TemporaryDirectory() as t:
            work=Path(t);root=work/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True)
            git(root,'checkout','-q','--detach',BASE);dest=root/DIR;dest.mkdir();(dest/'run.py').write_bytes((HERE/'run.py').read_bytes())
            git(root,'add',DIR);git(root,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','source-only test runner')
            ref=git(root,'rev-parse','HEAD').decode().strip();cmd=[sys.executable,'-I','-B',str(dest/'run.py')]
            sp.run([*cmd,'check','--ref',ref],cwd=root,check=True,timeout=180)
            sp.run([*cmd,'prepare','--ref',ref],cwd=root,check=True,timeout=180)
            self.assertNotEqual(sp.run([*cmd,'prepare','--ref',ref],cwd=root,capture_output=True,timeout=180).returncode,0)
            save=Path.cwd();os.chdir(root)
            try:
                r=load(dest/'run.py','e07_admission_runner');base,prior,old,follow,m,finalmap,g,first,filelist=r.load(root,ref)
                self.assertEqual(len(finalmap),36);self.assertEqual(r.mapsha(finalmap),r.NEW_MAP)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),36)
                _,inter,final=follow.project(root,ref)
                self.assertEqual(r.sha(inter[r.PRODUCT]),r.INTER);self.assertEqual(r.sha(final[r.PRODUCT]),r.POST)
                self.assertEqual(r.sha(final[r.CARD]),r.CARD_POST)
                r.verify_host_source(final[r.PRODUCT])
                for bad in (b'\nimport FoundationModels\n',b'\nlet window: ReadingWindow\n'):
                    with self.assertRaises(RuntimeError):r.verify_host_source(final[r.PRODUCT]+bad)
                calls=[]
                class Fake:
                    ok=True
                    def phase(self,rr,ww,label,command,*args):
                        calls.append(label)
                        if label.endswith('-compile'):
                            kind=label.split('-')[1];a=command[9];path,h,marker=r.FIXTURES[kind]
                            self.test.assertEqual(command[:9],['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk','synthetic-sdk','-parse-as-library'])
                            self.test.assertEqual(r.sha(a.read_bytes()),r.INTER if kind=='Character' else r.POST)
                            self.test.assertEqual(command[10],root/path);self.test.assertEqual(r.sha((root/path).read_bytes()),h)
                            self.test.assertEqual({str(x) for x in command if str(x).endswith('.swift')},{str(a),str(root/path)})
                            self.test.assertEqual(a,ww/'CharacterIntermediate.swift' if kind=='Character' else root/r.PRODUCT)
                        else:
                            kind=label.split('-')[1];self.test.assertEqual(command,[ww/('e07-'+kind)])
                            self.test.assertEqual(args,(120,r.FIXTURES[kind][2]))
                        return self.ok
                fake=Fake();fake.test=self
                for k in r.HOSTS:
                    d=work/k;d.mkdir();self.assertTrue(r.host(root,ref,fake,g,'synthetic-sdk',d,k,inter))
                self.assertEqual(calls,['E07-Character-compile','E07-Character-fixture','E07-Admission-compile','E07-Admission-fixture'])
                fake.ok=False;d=work/'failed';d.mkdir();self.assertFalse(r.host(root,ref,fake,g,'synthetic-sdk',d,'Character',inter));self.assertEqual(calls[-1],'E07-Character-compile')
                wrong=work/'wrong';wrong.mkdir()
                with self.assertRaises(RuntimeError):r.host(root,ref,fake,g,'synthetic-sdk',wrong,'Character',{r.PRODUCT:inter[r.PRODUCT]+b'\n'})
                fixture=root/r.FIXTURES['Admission'][0];saved=fixture.read_bytes();fixture.write_bytes(saved+b'\n')
                try:
                    with self.assertRaises(RuntimeError):r.host(root,ref,fake,g,'synthetic-sdk',wrong,'Admission',inter)
                finally:fixture.write_bytes(saved)
                old.toolchain=lambda *a:'synthetic-sdk';seen=[]
                def mock_build(rr,rf):
                    prepared=first.gate.assert_prepared(rr,rf);self.assertEqual(set(prepared),set(finalmap))
                    project=rr/'DuoReader.xcodeproj';project.mkdir();(project/'project.pbxproj').write_text('INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;')
                    for n,v in first.audit.EXPECTED.items():(rr/n).write_bytes(plistlib.dumps(v))
                    plists=first.audit.verify(rr,rf);first.audit.verify(rr,rf,plists)
                    seen.append(36);interdir=rr.parent/'derived/Build/Intermediates.noindex'
                    for target,prefix in filelist.TARGETS:
                        folder=interdir/(target+'.build/Objects-normal/arm64');folder.mkdir(parents=True,exist_ok=True)
                        paths=[str((rr/n).resolve()) for n in prepared if n.startswith(prefix)]
                        if len(seen)==2 and target=='DuoReader':paths=[p+'.disabled' if p==str((rr/r.CARD).resolve()) else p for p in paths]
                        (folder/'compiled.SwiftFileList').write_text('\n'.join(paths)+'\n')
                first.compiler=mock_build;base.app(root,ref,prior,old,follow,g,first,filelist)
                self.assertEqual(seen,[36]);shutil.rmtree(root/'DuoReader.xcodeproj')
                for n in first.audit.EXPECTED:(root/n).unlink()
                with self.assertRaisesRegex(RuntimeError,'missing exact compiler input records'):base.app(root,ref,prior,old,follow,g,first,filelist)
                self.assertEqual(seen,[36,36])
            finally:os.chdir(save)
    def test_separate_host_and_app_outcomes(self):
        r=load(HERE/'run.py','e07_admission_outcomes');raw=b'synthetic logs only';calls=[]
        class Old:
            def toolchain(self,*a):return 'synthetic-sdk'
            def verify_prepared(self,*a):pass
        class Follow:
            def project(self,*a):return {},{},{}
        class Prior:
            APP_MARKER='app'
            def phase(self,root,work,label,cmd,*args):
                calls.append(label);(work/(label+'.log')).write_bytes(raw);return self.appok
        prior=Prior()
        r.app_report=lambda root,ref,raw:{'synthetic':{}}
        for c,a,app in ((False,True,True),(True,False,True),(True,True,False),(True,True,True)):
            prior.appok=app;calls.clear()
            def host(root,ref,prior,g,sdk,work,kind,inter):calls.append(kind);return c if kind=='Character' else a
            r.host=host
            with contextlib.redirect_stdout(io.StringIO()) as out:
                if c and a and app:r.aggregate(REPO,BASE,None,prior,Old(),Follow(),None,None,None)
                else:
                    with self.assertRaises(RuntimeError):r.aggregate(REPO,BASE,None,prior,Old(),Follow(),None,None,None)
            self.assertEqual(calls,['Character','Admission','strict-app-execution'])
            self.assertEqual(r.MARKER in out.getvalue(),c and a and app)
            self.assertIn('E07_NEW_HOST Character '+('PASS' if c else 'FAIL'),out.getvalue())
            self.assertIn('E07_NEW_HOST Admission '+('PASS' if a else 'FAIL'),out.getvalue())
if __name__=='__main__':unittest.main()
