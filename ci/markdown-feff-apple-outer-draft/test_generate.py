"""Offline exact parent render, retained real shallow source preflight, no Apple calls."""
import os, shutil, subprocess as sp, sys, tempfile, types, unittest
from pathlib import Path
from unittest.mock import Mock, patch
import generate as g, execute as e
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_direct(self):
  exited=types.SimpleNamespace(si_pid=321)
  for states,pgid,sid,kill in (([None,None],321,321,True),([exited],321,321,False),([None,exited],321,321,False),([ChildProcessError()],321,321,False),([None],999,321,False),([None],321,999,False)):
   child=Mock(pid=321)
   with patch.object(e.os,"waitid",side_effect=states),patch.object(e.os,"getpgid",return_value=pgid),patch.object(e.os,"getsid",return_value=sid),patch.object(e.os,"killpg",side_effect=AssertionError("no group")) as group:
    e.stop_direct(child);self.assertEqual(child.kill.called,kill);child.wait.assert_called_once_with(timeout=5);group.assert_not_called()
 def test_physical_identity(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d).resolve();dev=root/"Developer";parent=dev/"Platforms/MacOSX.platform/Developer/SDKs";parent.mkdir(parents=True)
   physical=parent/"MacOSX.sdk";physical.mkdir();versioned=parent/"MacOSX27.3.sdk";versioned.symlink_to(physical.name)
   self.assertEqual(e.physical_sdk(str(versioned),dev),physical)
   with self.assertRaises(ValueError):e.physical_sdk(str(physical),dev)
   versioned.unlink();bridge=parent/"bridge";bridge.symlink_to(physical.name);versioned.symlink_to(bridge.name)
   with self.assertRaises(ValueError):e.physical_sdk(str(versioned),dev)
   versioned.unlink();bridge.unlink();outside=root/"other";outside.mkdir();versioned.symlink_to(outside)
   with self.assertRaises(ValueError):e.physical_sdk(str(versioned),dev)
   bindir=dev/"Toolchains/XcodeDefault.xctoolchain/usr/bin";bindir.mkdir(parents=True)
   exe=bindir/"swift-driver";exe.write_bytes(b"synthetic compiler");exe.chmod(0o700)
   swift=bindir/"swiftc";swift.symlink_to(exe.name)
   self.assertEqual(e.compiler_path(str(swift),dev),(swift,exe))
   exe.chmod(0o600)
   with self.assertRaises(ValueError):e.compiler_path(str(swift),dev)
   swift.unlink();swift.symlink_to(outside)
   with self.assertRaises(ValueError):e.compiler_path(str(swift),dev)
   data= root/"binary";data.write_bytes(b"synthetic-a");data.chmod(0o700)
   first=e.stable_file(data,1024,True);data.write_bytes(b"synthetic-b")
   self.assertNotEqual(e.stable_file(data,1024,True),first)
   with self.assertRaises(ValueError):e.regular(data,first[0])
   self.assertEqual(e.one_line(b"27.3\n"),"27.3")
   for r in (b"27.3",b"27.3\n\n",b"27.3\r\n"):
    with self.assertRaises(ValueError):e.one_line(r)
 def test_workflow(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d).resolve();repo=p/"repo"
   sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(repo)],check=True)
   def git(*a):return g.text(repo,*a)
   git("checkout","-q","--detach",g.text(REPO,"rev-parse","HEAD"));git("config","user.name","Offline");git("config","user.email","offline@example.invalid")
   dest=repo/g.DIR;dest.mkdir(parents=True,exist_ok=True)
   for n in g.FILES:shutil.copyfile(Path(__file__).parent/n,dest/n)
   git("add",g.DIR)
   if git("diff","--cached","--name-only"):git("commit","-qm","Offline candidate")
   parent=git("rev-parse","HEAD");raw=g.render(repo,parent)
   out=repo/g.NEW;out.write_text(raw);out.chmod(0o644)
   git("add",g.NEW);git("commit","-qm",g.MESSAGE);head=git("rev-parse","HEAD")
   g.verify(repo,parent,head)
   script="\n".join(x[10:] for x in raw.split("        run: |\n",1)[1].splitlines())+"\n"
   sp.run(["bash","-n"],input=script.encode(),check=True)
   body=script.split("phase=APPLE_STANDALONE",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",repo.as_uri())
   for depth,success in ((1024,True),(512,False)):
    runner=p/str(depth);runner.mkdir();fake=runner/"fake";fake.mkdir();sent=runner/"unexpected"
    for name in ("xcrun","xcodebuild","swiftc","codesign","simctl"):
     tool=fake/name;tool.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 99\n");tool.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,PATH=str(fake)+":"+os.environ["PATH"]);env.pop("RUNNER_DEBUG",None)
    env.update(GITHUB_TOKEN="synthetic-not-real",GITHUB_OUTPUT=str(runner/"output-sentinel"),GIT_CONFIG_COUNT="1",GIT_CONFIG_KEY_0="credential.helper",GIT_CONFIG_VALUE_0="forbidden",HOME=str(runner/"wrong-home"))
    run=sp.run(["bash","-c",body.replace("--depth=1024","--depth="+str(depth))],env=env,text=True,capture_output=True,timeout=180)
    self.assertEqual(run.returncode==0,success,run.stdout+run.stderr)
    self.assertEqual(e.SRC_MARK in run.stdout,success);self.assertNotIn(e.SDK_MARK,run.stdout);self.assertNotIn(e.FINAL_MARK,run.stdout);self.assertFalse(sent.exists());self.assertFalse((runner/"output-sentinel").exists());self.assertNotIn("synthetic-not-real",run.stdout+run.stderr)
    self.assertEqual(len(list(runner.glob("markdown-feff.*"))),1);self.assertIn("SCRATCH RETAINED",run.stdout)
   with self.assertRaises(ValueError):g.render(repo,head)
if __name__=="__main__":unittest.main()
