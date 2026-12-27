"""Run exact prior full synthetic replay suite with recorded help stream mocks."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import support as s
raw=s.old('test_native.py')
raw=s.once(raw,b"calls.append(args);return HELP if label=='privacy-help' else b''",b"calls.append(args);rows.append(dict(stdout=H.blob(b''),stderr=H.blob(HELP if label=='privacy-help' else b'')));return b''")
raw=s.once(raw,b"return b'unsupported' if mode=='bad-help' and label=='privacy-help' else HELP if label=='privacy-help' else b''",b"rows.append(dict(stdout=H.blob(b''),stderr=H.blob(b'unsupported' if mode=='bad-help' and label=='privacy-help' else HELP if label=='privacy-help' else b'')));return b''")
raw=s.once(raw,b"self.assertTrue(replay.validate(REPO,r,M)['actualOSRevocationTransaction'])",b"""self.assertTrue(replay.validate(REPO,r,M)['actualOSRevocationTransaction'])
   stderr=copy.deepcopy(r);row=stderr['revoke']['commands'][0];row.update(stdout=H.blob(b''),stderr=H.blob(HELP))
   self.assertTrue(replay.validate(REPO,stderr,M)['actualOSRevocationTransaction'])
   for a,b in ((HELP,HELP),(b'',b'')):
    bad=copy.deepcopy(stderr);bad['revoke']['commands'][0].update(stdout=H.blob(a),stderr=H.blob(b))
    with self.assertRaises(ValueError):replay.validate(REPO,bad,M)""")
exec(compile(raw,__file__,'exec'),globals())
