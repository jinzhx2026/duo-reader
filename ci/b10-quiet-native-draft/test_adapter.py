"""Mock-only exact path/ACK negative checks for dormant provider adapter."""
import json,plistlib,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import adapter
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
    def test_ack_and_rejection(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve()/str(uuid.uuid4())/'data'
            apps=root/'Containers/Data/Application'
            app=apps/str(uuid.uuid4());runner=apps/str(uuid.uuid4())
            (app/'tmp').mkdir(parents=True)
            (app/'Library/Preferences').mkdir(parents=True)
            folder=runner/'Documents'/('b10-cover-'+str(uuid.uuid4()))
            folder.mkdir(parents=True)
            (app/'tmp/shelf-events.tsv').write_bytes(b'7\t2\t2\treading')
            prefs=app/'Library/Preferences/com.jin.duoreader.plist'
            prefs.write_bytes(plistlib.dumps({'desk.quiet':False,'reader.sample.mist':json.dumps({'page':1,'visited':[0,1]}).encode()}))
            request=folder/'normal.start';request.write_bytes(b'10')
            m=adapter.Host(REPO,root.parent.name,root,1)
            def cmd(a,*,text,timeout):
                self.assertEqual(a[:4],['xcrun','simctl','get_app_container',m.uid])
                self.assertEqual(a[-1],'data');self.assertTrue(text);self.assertEqual(timeout,8)
                return str(app if a[4]=='com.jin.duoreader' else runner)
            with patch.object(adapter.sp,'check_output',side_effect=cmd),patch.object(adapter.time,'time',side_effect=[10.1,10.2,10.3,10.4]):
                m.accept(request)
            self.assertEqual((folder/'normal.start.ack').read_bytes(),b'10')
            self.assertFalse((folder/'normal.start.ack.tmp').exists())
            self.assertEqual(len(m.snapshots),1)
            self.assertEqual(m.snapshots[0]['request'],b'10')
            self.assertEqual(m.snapshots[0]['appContainer'],app.name)
            # Existing ACK may never be replaced, including on fresh bridge.
            n=adapter.Host(REPO,root.parent.name,root,1)
            with patch.object(adapter.sp,'check_output',side_effect=cmd),patch.object(adapter.time,'time',return_value=10.1),self.assertRaises(ValueError):n.accept(request)
            self.assertEqual((folder/'normal.start.ack').read_bytes(),b'10')
            # Foreign or symlink request cannot be acknowledged.
            foreign=Path(t)/'normal.start';foreign.write_bytes(b'10')
            with patch.object(adapter.sp,'check_output',side_effect=cmd),patch.object(adapter.time,'time',return_value=10.1),self.assertRaises(ValueError):n.accept(foreign)
            self.assertFalse(foreign.with_name('normal.start.ack').exists())
            (folder/'normal.start.ack').unlink();request.unlink();request.symlink_to(foreign)
            with patch.object(adapter.sp,'check_output',side_effect=cmd),patch.object(adapter.time,'time',return_value=10.1),self.assertRaises(ValueError):n.accept(request)
            self.assertFalse((folder/'normal.start.ack').exists())
if __name__=='__main__':unittest.main()
