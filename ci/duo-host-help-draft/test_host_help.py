import json
from pathlib import Path
import tempfile
import unittest
import host_help as h

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.log=Path(self.tmp.name)/"run.log";self.log.touch(mode=0o600)
        self.calls=[]
    def query(self,args,timeout):
        self.calls.append((args,timeout));label=dict((v,k) for k,v in h.COMMANDS)[args]
        return 0,{"version":"Xcode 27.3\nBuild version 27C47","sdk":"27.3"}.get(label,"exact installed help fixture"),""
    def runprobe(self,**kw):
        options=dict(executor=self.query,system="Darwin",arch="arm64",developer=h.DEVELOPER)
        options.update(kw);return h.run(self.log,**options)
    def rows(self):return [json.loads(x[len(h.MARKER)+1:]) for x in self.log.read_text().splitlines()]
    def test_exact_commands(self):
        self.assertTrue(self.runprobe());self.assertEqual([a for a,_ in self.calls],[a for _,a in h.COMMANDS])
        self.assertTrue(all(0<t<=10 for _,t in self.calls));r=self.rows()[-1]
        self.assertTrue(r["complete"]);self.assertFalse(r["capabilityEvidence"] or r["productEvidence"] or r["deviceTouched"])
    def test_nonzero_no_retry(self):
        def fail(a,t):self.calls.append((a,t));return 2,"private", "private err"
        self.assertFalse(self.runprobe(executor=fail));self.assertEqual(len(self.calls),1)
        self.assertFalse(self.rows()[-1]["complete"])
    def test_wrong_toolchain_no_help(self):
        def wrong(a,t):self.calls.append((a,t));return 0,"wrong",""
        self.assertFalse(self.runprobe(executor=wrong));self.assertEqual(len(self.calls),2)
    def test_deadline(self):
        times=iter([0,0,10,20,30,50,50]);self.assertFalse(self.runprobe(clock=lambda:next(times)))
        self.assertEqual(len(self.calls),4);self.assertEqual(self.rows()[-1]["seconds"],50)
    def test_link_and_public_path(self):
        target=self.log.with_name("other");self.log.rename(target);self.log.symlink_to(target)
        with self.assertRaises(OSError):self.runprobe()
        self.assertEqual(len(self.calls),0)
    def test_oversize_private(self):
        self.assertFalse(self.runprobe(executor=lambda a,t:(0,"x"*(h.MAX+1),"")))
        self.assertEqual(len(self.rows()),1)
    def test_wrong_platform(self):
        self.assertFalse(self.runprobe(system="Linux"));self.assertEqual(len(self.calls),0)

if __name__=="__main__":unittest.main()
