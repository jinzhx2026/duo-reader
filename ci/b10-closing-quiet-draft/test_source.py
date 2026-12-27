"""Exact frozen single-path source check, isolated reversible patch and synthetic setting matrix."""
import hashlib, pathlib, subprocess as sp, sys, tempfile, unittest
P=pathlib.Path(sys.argv.pop(1)).resolve()
HERE=pathlib.Path(__file__).resolve().parent
PATH='DuoReader/ClosingJacket.swift'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
PRE='9717458bb842db7ceaeb6740cf5224a173c7ce6a2925898149601793d2839abb'
POST='6c8e95807781a5d35fe876f9aede4f5ba95b4f781c62d817973162157c4960d7'
PATCH='aa2b43b2c666d03442f687854adddaecc07312e0398b50267bb38d82783875ad'
OLD='    @Environment(\\.accessibilityReduceMotion) private var reduceMotion\n'
NEW='    @Environment(\\.accessibilityReduceMotion) private var deviceReduced\n    @AppStorage("desk.quiet") private var quietDesk = false\n    private var reduceMotion: Bool { deviceReduced || quietDesk }\n'
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(P),*a])
class Tests(unittest.TestCase):
    def test_exact_baseline_forward_reverse(self):
        original=git('show',BASE+':'+PATH); self.assertEqual(sha(original),PRE)
        self.assertEqual(original,git('show','HEAD:'+PATH))
        self.assertEqual(original,(P/PATH).read_bytes())
        patch=(HERE/'closing-quiet.patch').read_bytes();self.assertEqual(sha(patch),PATCH)
        with tempfile.TemporaryDirectory() as d:
            q=pathlib.Path(d); f=q/PATH;f.parent.mkdir();f.write_bytes(original)
            def apply(*args):sp.run(['git','apply',*args,'-'],input=patch,cwd=q,check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            apply('--check');apply();after=f.read_bytes()
            self.assertEqual(sha(after),POST)
            self.assertEqual(after,original.decode().replace(OLD,NEW).encode())
            apply('--reverse','--check');apply('--reverse');self.assertEqual(f.read_bytes(),original)
            f.write_bytes(original.replace(OLD.encode(),b'    // drift\n'))
            result=sp.run(['git','apply','--check','-'],input=patch,cwd=q,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            self.assertNotEqual(result.returncode,0)
    def test_exact_branches_and_source_bound_setting_matrix(self):
        before=git('show',BASE+':'+PATH).decode(); after=before.replace(OLD,NEW)
        self.assertEqual(after.count(NEW),1)
        for token in ('let fit = receding && !reduceMotion','covered || reduceMotion ? 0 : -90','!covered && reduceMotion ? 0 : 1','reduceMotion ? 0.16 : 0.68','if reduceMotion {\n                    blend()\n                    return','withAnimation(.easeInOut(duration: 0.42), completionCriteria: .removed)','withAnimation(.easeInOut(duration: 0.14), completionCriteria: .removed)','onCovered()','onSeated()'):
            self.assertEqual(before.count(token),1);self.assertEqual(after.count(token),1)
        self.assertLess(after.index('onCovered()'),after.index('onSeated()'))
        def projected(reduced):return (0,0,.16,0,.14) if reduced else (-90,1,.68,.42,.14)
        for device,quiet in ((False,False),(False,True),(True,False),(True,True)):
            old=projected(device);new=projected(device or quiet)
            if quiet and not device:self.assertEqual((old,new),((-90,1,.68,.42,.14),(0,0,.16,0,.14)))
            else:self.assertEqual(old,new)
        self.assertIn('@AppStorage("desk.quiet")',git('show','HEAD:DuoReader/LampSettings.swift').decode())
if __name__=='__main__':unittest.main()
