import json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import run as r
ROOT=Path.cwd().resolve();RUN='1234';COMMIT='a'*40;U='12345678-1234-1234-1234-123456789ABC'
class Driver(unittest.TestCase):
    def test_exact_driver_order_failure_never_seals(self):
        for failure in ('none','native','cleanup','decode'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as t:
                top=Path(t).resolve();scratch=top/'scratch';folder=top/'folder';transfer=top/'transfer'
                for p in (scratch,folder,transfer):p.mkdir(mode=0o700)
                calls=[];cancel=r.outer.Cancel()
                def lifecycle(repo,build,out):
                    calls.append('lifecycle')
                    if failure=='native':raise RuntimeError('native failed')
                    out.mkdir(mode=0o700)
                    phone=dict(udid=U,case='K2');cleanup=dict(cleanupConfirmed=failure!='cleanup',created=True,udid=U)
                    for name,value in (('phone.json',phone),('cleanup.json',cleanup)):
                        p=out/name;p.write_text(json.dumps(value));p.chmod(0o600)
                def decode(repo,out):
                    calls.append('decoder')
                    if failure=='decode':raise RuntimeError('decode failed')
                def seal(folder,transfer,runid,commit,u,left,age,cancel):
                    calls.append('seal');self.assertEqual(u,U);self.assertIn('--udid',left);self.assertIn(str(ROOT/r.DIR/'pack_worker.py'),left);return 'b'*64
                comp=SimpleNamespace(ORIGINAL='exact',source=lambda *a:b'',load=lambda *a:SimpleNamespace(decode_original=decode))
                version=SimpleNamespace(SCHEMA='K2-STATE-3',bound=lambda *a:(None,None,comp,None,None),compile_lifecycle=lambda *a:SimpleNamespace(diagnostic=lifecycle))
                receipt=SimpleNamespace(VERSION='K2-STRUCTURAL-2',obj=json.loads,CASE='K2');adapter=SimpleNamespace(load=lambda *a:(receipt,version))
                safe=r.outer.safe
                def source(p,limit,mode=None):
                    if p==ROOT/r.DIR/'pack_worker.py':return b'exact worker synthetic'
                    return safe(p,limit,mode)
                with patch.object(r.platform,'system',return_value='Darwin'),patch.object(r.platform,'machine',return_value='arm64'),patch.object(r,'verified_age',return_value=Path('/synthetic-age')),patch.object(r.outer,'before_decode'),patch.object(r.worker,'load',return_value=adapter),patch.object(r.outer,'seal',side_effect=seal),patch.object(r.outer,'safe',side_effect=source):
                    if failure=='none':self.assertEqual(r.run(ROOT,scratch,folder,transfer,'age','archive',RUN,COMMIT,cancel),'b'*64);self.assertEqual(calls,['lifecycle','decoder','seal'])
                    else:
                        with self.assertRaises(RuntimeError):r.run(ROOT,scratch,folder,transfer,'age','archive',RUN,COMMIT,cancel)
                        self.assertNotIn('seal',calls)
                        self.assertEqual(calls,['lifecycle','decoder'] if failure=='decode' else ['lifecycle'])
    def test_non_mac_refuses_before_actual_calls(self):
        with tempfile.TemporaryDirectory() as t:
            top=Path(t).resolve();dirs=[top/n for n in ('scratch','folder','transfer')]
            for p in dirs:p.mkdir(mode=0o700)
            with patch.object(r.platform,'system',return_value='Linux'),patch.object(r,'verified_age') as age:
                with self.assertRaisesRegex(RuntimeError,'Apple Silicon Mac'):r.run(ROOT,*dirs,'age','archive',RUN,COMMIT,r.outer.Cancel())
                age.assert_not_called()
if __name__=='__main__':unittest.main()
