"""Exact actual source37 and synthetic raw lifecycle/ACK counterexamples, no native."""
import copy,importlib.util,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import prepare as p
import replay as r
import host_observation as host
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
PHONE="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee";CONTAINER="11111111-2222-3333-4444-555555555555"
def event(name,t,pid=11,i=False,s=False,h=False):
    return dict(event=name,margin="controls",value="anchor=1 mode=book pages=1 tools=horizontal",pid=pid,introduced=i,seen=s,hint=h,defaultsIntroduced=i,defaultsSeen=s,epoch=t)
def raw(events):return b"".join(r.canonical(e)+b"\n" for e in events)
def plist(i,s):return plistlib.dumps({r.LEGACY:i,r.SEEN:s},fmt=plistlib.FMT_BINARY)
def synthetic():
    first=[event("mount",103),event("task-start",103.01),event("hint-mounted",103.42,s=True,h=True)]
    cold=first+[event("mount",108,22,s=True),event("task-start",108.01,22,s=True),event("skip-initial",108.02,22,s=True)]
    final=cold+[event("unmount",114.3,22,i=True,s=True),event("mount",115,22,i=True,s=True),event("task-start",115.01,22,i=True,s=True),event("skip-initial",115.02,22,i=True,s=True)]
    snapshots={
        "initial":dict(events=None,prefs=None),
        "midpoint":dict(events=raw(first),prefs=plist(False,True)),
        "stopped":dict(events=raw(first),prefs=plist(False,True)),
        "cold":dict(events=raw(cold),prefs=plist(False,True)),
        "final":dict(events=raw(final),prefs=plist(True,True)),
    }
    rows=[]
    for stage,t,b,e,pids in (("initial",100,100.1,100.2,[11]),("midpoint",102,103.45,103.55,[11]),("stopped",104.6,104.7,104.8,[]),("cold",113.1,113.15,113.2,[22]),("final",120.3,120.4,120.5,[22])):
        v=snapshots[stage];row=dict(stage=stage,udid=PHONE,container=CONTAINER,signalEpoch=t,readStart=b,readEnd=e,pids=pids)
        for k in ("events","prefs"):row[k+"Bytes"]=len(v[k]) if v[k] else 0;row[k+"SHA256"]=r.sha(v[k]) if v[k] else None
        rows.append(row)
    ack=dict(version="A02-MIDPOINT-ACK-1",requestEpoch=102,mountedEpoch=103.42,observationEpoch=103.55,ackEpoch=103.60,pid=11,introduced=False,seen=True,logSHA256=r.sha(raw(first)),prefsSHA256=r.sha(plist(False,True)))
    log="\n".join([
        "A02MID_ARM 01-first-midpoint start 100","A02MID_UI first-begin 101","A02MID_ARM 01-first-midpoint midpoint 102",
        "A02MID_ACK "+r.canonical(ack).decode(),"A02MID_TERMINATE 103.80","A02MID_UI stopped 104.5","A02MID_ARM 01-first-midpoint end 104.6",
        "A02MID_ARM 02-cold-suppression start 105","A02MID_UI relaunched 106","A02MID_UI cold-begin 107",
        "A02MID_STABLE cold-window-end 108.1 112.9 4.8","A02MID_UI cold-window-end 113",
        "A02MID_ARM 02-cold-suppression cold-suppressed 113.1","A02MID_UI long-press-begin 114","A02MID_UI long-press-open 114.5",
        "A02MID_UI focus-hide 115.2","A02MID_STABLE final-window-end 115.3 120.1 4.8","A02MID_UI final-window-end 120.2",
        "A02MID_ARM 02-cold-suppression end 120.3"])
    return rows,snapshots,log,ack
class Clock:
    def __init__(self):self.t=103.44
    def time(self):self.t+=.035;return self.t
    def monotonic(self):return self.t
    def sleep(self,n):self.t+=n+.025
class Tests(unittest.TestCase):
    def test_midpoint_raw_replay_and_counterexamples(self):
        rows,snap,log,ack=synthetic();out=r.verify(rows,snap,PHONE,log)
        self.assertTrue(out["coldSeenSuppression"]);self.assertFalse(out["legacyDismissalBeforeColdGesture"]);self.assertFalse(out["firstCompleted"]);self.assertFalse(out["guaranteedHardKillFlush"])
        malformed=(log.replace("A02MID_TERMINATE 103.80","A02MID_TERMINATE 106.30"),
                   log.replace("A02MID_STABLE cold-window-end 108.1 112.9 4.8","A02MID_STABLE cold-window-end 108.1 110.0 1.9"),
                   log.replace('"ackEpoch":103.6','"ackEpoch":105.5'),
                   log.replace("A02MID_UI stopped 104.5","A02MID_UI stopped 103.5"),
                   log.replace('"introduced":false','"introduced":true'))
        for bad in malformed:
            with self.assertRaises(ValueError):r.verify(rows,snap,PHONE,bad)
        for stage,i,s in (("midpoint",False,False),("stopped",True,True),("cold",True,True),("final",False,True)):
            a=copy.deepcopy(rows);b=copy.deepcopy(snap);b[stage]["prefs"]=plist(i,s);row=a[r.STAGES.index(stage)];row["prefsBytes"]=len(b[stage]["prefs"]);row["prefsSHA256"]=r.sha(b[stage]["prefs"])
            with self.assertRaises(ValueError):r.verify(a,b,PHONE,log)
        bad=copy.deepcopy(rows);bad[3]["pids"]=[11];bad[4]["pids"]=[11]
        with self.assertRaises(ValueError):r.verify(bad,snap,PHONE,log)
        bad=copy.deepcopy(snap);b=copy.deepcopy(rows);bad["cold"]["events"]=bad["cold"]["events"].replace(b'"skip-initial"',b'"hint-mounted"')
        b[3]["eventsBytes"]=len(bad["cold"]["events"]);b[3]["eventsSHA256"]=r.sha(bad["cold"]["events"])
        with self.assertRaises(ValueError):r.verify(b,bad,PHONE,log)
    def test_read_only_midpoint_ack_gate(self):
        rows,snap,log,ack=synthetic()
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t).resolve();signal=folder/"01-first-midpoint.midpoint";signal.write_text("102")
            data=folder/CONTAINER;data.mkdir()
            with patch.object(host,"container",return_value=data),patch.object(host,"pids",return_value=[11]),patch.object(host,"raw_state",return_value=snap["midpoint"]),patch.object(host,"time",Clock()):
                row,state,value=host.watch_midpoint(folder,PHONE,signal,rows[0])
                r.ack_check(value,row,r.events(state["events"])[-1],state["events"],state["prefs"])
                ackfile=signal.with_name(signal.name+".ack");self.assertEqual(r.parse(ackfile.read_bytes()),value)
                ackfile.unlink()
            # Actual raw seen false, or already legacy true, cannot emit ACK.
            for bad in (plist(False,False),plist(True,True)):
                state=dict(events=snap["midpoint"]["events"],prefs=bad)
                with patch.object(host,"container",return_value=data),patch.object(host,"pids",return_value=[11]),patch.object(host,"raw_state",return_value=state),patch.object(host,"time",Clock()):
                    with self.assertRaises(RuntimeError):host.watch_midpoint(folder,PHONE,signal,rows[0])
                    self.assertFalse(signal.with_name(signal.name+".ack").exists())
    def test_exact_source37_and_reverse(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git=lambda *a:sp.check_output(["git","-C",str(root),*a],timeout=90)
            git("checkout","-q","--detach",p.FREEZE);folder=root/p.DIR;folder.mkdir()
            for n in HERE.iterdir():
                if n.is_file():shutil.copy(n,folder/n.name)
            git("add",p.DIR);git("-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","synthetic exact A02 midpoint")
            ref=git("rev-parse","HEAD").decode().strip();cmd=[sys.executable,"-I","-B",str(folder/"prepare.py")]
            for mode in ("check","prepare","verify"):sp.run([*cmd,mode,"--ref",ref],cwd=root,check=True,timeout=240)
            saved=Path.cwd();os.chdir(root)
            try:
                old,follow,g,finalmap=p.load(root,ref);self.assertEqual(len(finalmap),37);self.assertEqual(p.mapsha(finalmap),p.MAP37)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),37)
                self.assertEqual(p.sha((root/p.PAPER).read_bytes()),p.OBS_POST)
                text=(root/p.UI).read_text()
                for s in ("app.terminate()","app.wait(for: .notRunning","fullWindow(\"cold-window-end\")","midpointAck","press(forDuration: 0.7)","focus-hide"):self.assertIn(s,text)
                self.assertNotIn("UserDefaults",text);self.assertNotIn("launchEnvironment",text)
                paper=(root/p.PAPER).read_text();self.assertEqual(paper.count("seenBefore = true"),1);self.assertIn('logA02Midpoint("hint-mounted")',paper);self.assertIn("defaults.bool(forKey:",paper)
                alter=root/p.PAPER;original=alter.read_bytes();alter.write_bytes(original+b"\n")
                with self.assertRaises(RuntimeError):old.verify_prepared(root,ref,follow,g)
                alter.write_bytes(original)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),37)
            finally:os.chdir(saved)
if __name__=="__main__":unittest.main()
