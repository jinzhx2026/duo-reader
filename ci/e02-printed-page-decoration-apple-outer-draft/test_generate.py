"""Exact child, direct-child negatives and genuine shallow source-only replay."""
import hashlib,os,subprocess as sp,sys,tempfile,unittest,types
from pathlib import Path
from unittest.mock import Mock,patch
import yaml
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import generate as g,execute as e
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.cwd=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo'
    sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True);os.chdir(cls.repo)
    cls.git('config','user.name','Offline E02 Printed Page Decoration Apple');cls.git('config','user.email','offline@example.invalid')
    global PARENT
    if not cls.git('ls-tree',PARENT,'--',g.OWN):
        cls.git('read-tree',PARENT)
        for n in g.FILES:
            raw=(HERE/n).read_bytes();oid=cls.git('hash-object','-w','--stdin',data=raw);cls.git('update-index','--add','--cacheinfo',f'100644,{oid},{g.OWN}/{n}')
        PARENT=cls.git('commit-tree',cls.git('write-tree'),'-p',PARENT,'-F','-',data=b'isolated dormant outer package\n')
 @classmethod
 def tearDownClass(cls):os.chdir(cls.cwd);cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
    self.git('read-tree',parent)
    for path,raw,mode in files:
        oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
    ordinary=self.git('commit-tree',self.git('write-tree'),'-p',parent,'-F','-',data=message.encode()+b'\n')
    raw=sp.check_output(['git','cat-file','commit',ordinary]);self.assertTrue(raw.endswith(message.encode()+b'\n'))
    # GitHub API activation commits have no trailing LF in the raw message.
    return self.git('hash-object','-t','commit','-w','--stdin',data=raw[:-1])
 def child(self,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
    raw=g.render(PARENT)[0].encode() if raw is None else raw
    return self.commit(PARENT,[(g.NEW,raw,mode),*extra],message)
 def test_scope_raw_trigger_and_commands(self):
    text,pins,counts=g.render(PARENT);head=self.child();g.verify(PARENT,head);self.assertEqual(len(pins),13)
    self.assertEqual(set(counts),{g.BASE,g.FREEZE});self.assertLess(max(counts.values())+g.RESERVE,g.DEPTH)
    wf=yaml.safe_load(text);job=wf['jobs']['pure-swift'];self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]})
    self.assertEqual(wf['permissions'],{});self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],11)
    self.assertEqual(job['concurrency'],{'group':'duo-f04-independent-host-273','cancel-in-progress':False});self.assertIn(PARENT,job['if']);self.assertIn(g.MESSAGE,job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
    self.assertEqual(len(job['steps']),1);run=job['steps'][0]['run']
    for token in ('env -i PATH=','GITHUB_ACTIONS=','RUNNER_ENVIRONMENT=','CAPS=(5,90,30,5,5,5,5,10,5,5,5,5,45,5,30,30,30,30,15,90,15,30,5)','stop_direct(p)','phase=','E02_PRINTED_PAGE_DECORATION_SOURCE_SCOPE_OK','SCRATCH RETAINED'):
        self.assertIn(token,run)
    for forbidden in ('build-for-testing','simctl','codesign','upload-artifact','curl','secrets.','git push','actions/','rm -rf','os.killpg('):
        self.assertNotIn(forbidden,text)
    sp.run(['bash','-n'],input=run.encode(),check=True)
    raw=sp.check_output(['git','cat-file','commit',head]);e.raw_commit(raw,PARENT,g.MESSAGE)
    self.assertEqual(sp.check_output(['git','show','-s','--format=%B',head]),g.MESSAGE.encode()+b'\n')
    for altered in (raw+b'\n',raw+b'\n\n',raw[:-1],raw.replace(g.MESSAGE.encode(),b'wrong')):
        with self.assertRaises(ValueError):e.raw_commit(altered,PARENT,g.MESSAGE)
        bad=self.git('hash-object','-t','commit','-w','--stdin',data=altered)
        with self.assertRaises(ValueError):g.verify(PARENT,bad)
 def test_fail_closed_scope_pins_depth(self):
    raw=g.render(PARENT)[0]
    for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace("'depth': 64","'depth': 2").encode()}):
        with self.assertRaises(ValueError):g.verify(PARENT,self.child(**opts))
    for p in (*g.PINS,g.DIR+'/other.swift',g.OWN+'/extra.py','DuoReader/KnowledgeMap.swift'):
        with self.subTest(path=p),self.assertRaises(ValueError):g.render(self.commit(PARENT,[(p,b'drift','100644')],'drift'))
    with self.assertRaises(ValueError):g.render(self.child())
    g.reserve(54)
    with self.assertRaises(ValueError):g.reserve(55)
 def test_direct_signal_and_full_budget(self):
    exited=types.SimpleNamespace(si_pid=321)
    for states,pg,sid,kill in (([None,None],321,321,True),([exited],321,321,False),([None,exited],321,321,False),([ChildProcessError()],321,321,False),([ProcessLookupError()],321,321,False),([None],22,321,False),([None],321,22,False),([NotImplementedError()],321,321,False)):
        child=Mock(pid=321)
        with patch.object(e.os,'waitid',side_effect=states),patch.object(e.os,'getpgid',return_value=pg),patch.object(e.os,'getsid',return_value=sid),patch.object(e.os,'killpg',side_effect=AssertionError('forbidden')) as group:
            e.stop_direct(child);self.assertEqual(child.kill.called,kill);child.wait.assert_called_once_with(timeout=5);group.assert_not_called()
    self.assertEqual(e.CAPS,(5,90,30,5,5,5,5,10,5,5,5,5,45,5,30,30,30,30,15,90,15,30,5))
    self.assertLess(sum(e.CAPS)+e.STOP*len(e.CAPS),e.LIMIT);self.assertEqual(sum(e.CAPS)+e.STOP*len(e.CAPS),615);self.assertLess(e.LIMIT,660)
 def test_exact_foundation_staging(self):
    config=dict(helper=g.DIR+'/PrintedPageDecoration.swift.txt',fixture=g.DIR+'/PrintedPageDecorationChecks.swift',pins=g.PINS,helper_stage_sha=g.HELPER_STAGE_SHA)
    data=e.stage_payloads(config,SOURCE)
    original=(SOURCE/config['helper']).read_bytes()
    staged,digest=data[e.HELPER_STAGE_NAME]
    self.assertEqual(staged,b'import Foundation\n'+original)
    self.assertEqual(digest,'d54037e77bed88c012979b3c81d288604a4daa5ba6f13b1250c154d377b2d517')
    self.assertEqual(hashlib.sha256(staged).hexdigest(),g.HELPER_STAGE_SHA)
    self.assertEqual(hashlib.sha256(original).hexdigest(),g.PINS[config['helper']])
    self.assertEqual(data[e.FIXTURE_STAGE_NAME][0],(SOURCE/config['fixture']).read_bytes())
    stage=self.top/'swift';binary=stage/'probe'
    self.assertEqual(e.compile_argv('/usr/bin/swiftc',stage,binary,self.top/'SDK'),['/usr/bin/swiftc','-sdk',str(self.top/'SDK'),'-module-cache-path',str(stage/'module-cache'),'-parse-as-library','PrintedPageDecoration.swift','PrintedPageDecorationChecks.swift','-o',str(binary)])
    with self.assertRaises(ValueError):e.stage_payloads(dict(config,helper_stage_sha='0'*64),SOURCE)
    run=yaml.safe_load(g.render(PARENT)[0])['jobs']['pure-swift']['steps'][0]['run']
    self.assertIn("command('compile',compile_argv(swift,stage,binary,sdk),90,stage)",run)
    self.assertIn("need(stage_payloads(config,repo)==payloads",run)
    self.assertNotIn('print(raw)',run);self.assertNotIn('print(staged)',run)
 def test_canonical_sdk_and_compiler_identity(self):
    with tempfile.TemporaryDirectory(dir=self.top) as tmp:
        dev=Path(tmp).resolve()/'Developer';parent=dev/'Platforms/MacOSX.platform/Developer/SDKs';parent.mkdir(parents=True)
        versioned=parent/'MacOSX27.3.sdk';generic=parent/'MacOSX.sdk'
        generic.mkdir();versioned.symlink_to(generic.name)
        self.assertEqual(e.physical_sdk(str(versioned),dev),generic)
        with self.assertRaises(ValueError):e.physical_sdk(str(generic),dev)
        versioned.unlink();generic.rmdir();versioned.mkdir();generic.symlink_to(versioned)
        self.assertEqual(e.physical_sdk(str(versioned),dev),versioned)
        generic.unlink();versioned.rmdir()
        foreign=Path(tmp).resolve()/'MacOSX27.3.sdk';foreign.mkdir()
        versioned.symlink_to(foreign);generic.symlink_to(foreign)
        with self.assertRaises(ValueError):e.physical_sdk(str(versioned),dev)
        versioned.unlink();generic.unlink()
        other=parent/'Other.sdk';other.mkdir();versioned.symlink_to(other.name);generic.symlink_to(other.name)
        with self.assertRaises(ValueError):e.physical_sdk(str(versioned),dev)
        versioned.unlink();generic.unlink();generic.mkdir()
        middle=parent/'Middle.sdk';middle.symlink_to(generic.name);versioned.symlink_to(middle.name)
        with self.assertRaises(ValueError):e.physical_sdk(str(versioned),dev)
        bindir=dev/'Toolchains/XcodeDefault.xctoolchain/usr/bin';bindir.mkdir(parents=True)
        driver=bindir/'swift-driver';driver.write_text('synthetic, never executed');driver.chmod(0o700)
        swift=bindir/'swiftc';swift.symlink_to(driver.name)
        self.assertEqual(e.compiler_path(str(swift),dev),str(swift))
        swift.unlink();outside=Path(tmp).resolve()/'external';outside.write_text('synthetic');outside.chmod(0o700);swift.symlink_to(outside)
        with self.assertRaises(ValueError):e.compiler_path(str(swift),dev)
        with self.assertRaises(ValueError):e.compiler_path(str(driver),dev)
    for bad in (b'27.3',b'27.3\n\n',b'27.3\r\n'):
        with self.assertRaises(ValueError):e.one_line(bad)
    self.assertEqual(e.one_line(b'27.3\n'),'27.3')
    run=yaml.safe_load(g.render(PARENT)[0])['jobs']['pure-swift']['steps'][0]['run']
    for marker in ('Xcode 27.3', 'Build version 27C47', 'physical_sdk(', 'arm64-apple-macosx', '/usr/bin/lipo', 'E02_PRINTED_PAGE_DECORATION_APPLE_FOUNDATION_OK'):
        self.assertIn(marker,run)
 def test_real_shallow_source_only_retained(self):
    text=g.render(PARENT)[0];head=self.child();self.git('update-ref','refs/heads/offline-e02-printed-page-apple',head)
    run=yaml.safe_load(text)['jobs']['pure-swift']['steps'][0]['run']
    self.assertEqual(run.count('run(CONFIG)'),1)
    script=run.replace('run(CONFIG)','run(CONFIG,source_only=True,offline=True)').replace("'url': 'https://github.com/jinzhx2026/duo-reader.git'","'url': "+repr(self.repo.as_uri()))
    fake=self.top/'fake';fake.mkdir();sent=self.top/'SENTINEL'
    for name in ('swiftc','xcrun','xcodebuild','simctl','codesign','age','curl'):
        p=fake/name;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    for depth in (g.DEPTH,2,1):
        with self.subTest(depth=depth),tempfile.TemporaryDirectory(dir=self.top) as d:
            env=dict(os.environ,RUNNER_TEMP=d,GITHUB_SHA=head,PATH=str(fake)+':'+os.environ['PATH'],GITHUB_ACTIONS='true',RUNNER_ENVIRONMENT='github-hosted');env.pop('RUNNER_DEBUG',None)
            result=sp.run(['bash','-c',script.replace("'depth': 64","'depth': "+str(depth))],env=env,text=True,capture_output=True,timeout=180)
            self.assertEqual(result.returncode==0,depth==g.DEPTH,result.stdout+result.stderr)
            self.assertEqual(e.SOURCE_MARK in result.stdout,depth==g.DEPTH)
            self.assertNotIn(e.FINAL_MARK,result.stdout);self.assertIn('SCRATCH RETAINED',result.stdout)
            self.assertEqual(len(list(Path(d).iterdir())),1);self.assertFalse(sent.exists())
if __name__=='__main__':unittest.main()
