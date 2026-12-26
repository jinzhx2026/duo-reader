"""Actual isolated B08 source checks and synthetic observer replay negatives."""
import copy,json,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import prepare as p
import replay as r
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
def fixture():
    events=[];log=['B08_QUIET 关闭 99'];seq=0;intensity=0.
    for i,(n,a,b,k) in enumerate(r.STAGES):
        t=100+i*10
        if k=='quiet':log.append('B08_QUIET 开启 '+str(t-1));seq=0;intensity=0.
        log.extend([f'B08_UI begin {n} {a} {t}',f'B08_UI end {n} {b} {t+5}'])
        common=dict(quiet=k=='quiet',reduced=False)
        def row(phase,epoch,**v):events.append(dict(phase=phase,epoch=epoch,**common,**v))
        if k=='boundary':
            row('boundary',t+1,base=0,page=0,**{'from':-.5},projected=-.5,target=None,sequence=seq,intensity=intensity)
            continue
        lid=f'00000000-0000-0000-0000-{i+1:012x}';target=None if k=='cancel' else b-1
        grip=.16 if n.startswith('corner') else .5;speed=4. if 'fast' in n or k=='quiet' else 0.
        row('release',t+1,landing=lid,base=a-1,page=a-1,**{'from':-.5 if b<a else .5},projected=-.6 if b<a else .6,target=target,grip=grip,speed=speed,sequence=seq,intensity=intensity)
        oldseq,oldi=seq,intensity
        if k=='normal':seq+=1;intensity=.24+.15*(1-abs(2*grip-1))+.14*min(1,speed/4)
        row('settled',t+2,landing=lid,target=target,pageBefore=a-1,pageAfter=b-1,oldSequence=oldseq,newSequence=seq,oldIntensity=oldi,newIntensity=intensity)
        if k=='normal':row('feedback',t+2.2,oldSequence=oldseq,newSequence=seq,oldIntensity=oldi,newIntensity=intensity,request=intensity)
    log.append('B08_QUIET 关闭 190')
    return events,'\n'.join(log)+'\n'
def packed(events):return '\n'.join(json.dumps(e,sort_keys=True) for e in events).encode()
class Tests(unittest.TestCase):
    def test_synthetic_positive_and_actual_contrast_failures(self):
        e,log=fixture();result=r.evaluate(packed(e),log);self.assertEqual(result['requests'],6);self.assertFalse(result['physicalVibrationEvidence']);self.assertTrue(result['quietSilent'])
        for field,value in [('speed',0),('grip',.16)]:
            bad=copy.deepcopy(e)
            release=next(x for x in bad if x['phase']=='release' and 160<x['epoch']<165)
            release[field]=value
            with self.assertRaises(ValueError):r.evaluate(packed(bad),log)
        # Recompute internally consistent fast requests but actual measured
        # speed is slow: still reject absent same-direction contrast.
        bad=copy.deepcopy(e)
        for x in bad:
            if 160<x['epoch']<165:
                if x['phase']=='release':x['speed']=0
                elif x['phase']=='settled':x['newIntensity']=.39
                else:x['newIntensity']=.39;x['request']=.39
            elif 170<x['epoch']<175:
                if x['phase']=='release':x['intensity']=.39
                else:x['oldIntensity']=.39
        with self.assertRaisesRegex(ValueError,'slow/fast contrast'):r.evaluate(packed(bad),log)
    def test_identity_timing_real_ui_and_silence_negatives(self):
        base,log=fixture()
        for bad_log in (log.replace('B08_UI end cancel 1','B08_UI end cancel 2'),log.replace('B08_QUIET 开启 179\n',''),log+'B08_UI end cancel 1 200\n'):
            with self.assertRaises(ValueError):r.evaluate(packed(base),bad_log)
        alterations=[
            lambda e:e.pop(0),
            lambda e:e[1].update(phase='malformed'),
            lambda e:next(x for x in e if x['phase']=='settled').update(landing='FFFFFFFF-FFFF-FFFF-FFFF-FFFFFFFFFFFF'),
            lambda e:next(x for x in e if x['phase']=='feedback').update(request=.9),
            lambda e:next(x for x in e if x['phase']=='feedback').update(newSequence=True),
            lambda e:next(x for x in e if x['phase']=='settled').update(pageAfter=2),
            lambda e:next(x for x in e if x['phase']=='release').update(epoch=99.5),
            lambda e:next(x for x in e if x['quiet']).update(quiet=False),
            lambda e:e.append(dict(e[-1],epoch=190.5)),
            lambda e:e.append(dict(phase='feedback',epoch=184,oldSequence=0,newSequence=1,oldIntensity=0.,newIntensity=.53,request=.53,quiet=True,reduced=False))]
        for mutate in alterations:
            bad=copy.deepcopy(base);mutate(bad)
            with self.assertRaises(ValueError):r.evaluate(packed(bad),log)
    def test_exact_three_prepared_paths_reverse_observer_and_drift(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True,timeout=60)
            p.git(root,'checkout','-q','--detach',REF)
            out=p.prepare(root,REF,p.CASE);self.assertEqual(out['paths'],p.POST)
            for path,h in p.POST.items():self.assertEqual(p.sha((root/path).read_bytes()),h)
            p.git(root,'apply','--reverse','--check',p.OBSERVER);p.git(root,'apply','--reverse',p.OBSERVER)
            self.assertEqual(p.sha((root/p.SPREAD).read_bytes()),p.MIDDLE[p.SPREAD])
            self.assertEqual(p.sha((root/p.WINDOW).read_bytes()),p.MIDDLE[p.WINDOW])
            with self.assertRaises(ValueError):p.prepare(root,REF,p.CASE)
            p.git(root,'reset','--hard',REF);(root/p.DEST).unlink()
            self.assertEqual(p.git(root,'status','--porcelain','--untracked-files=all'),b'')
            for case,ref in ((p.CASE+'Extra',REF),(p.CASE,REF[:8])):
                with self.assertRaises(ValueError):p.prepare(root,ref,case)
                self.assertFalse((root/p.DEST).exists())
            (root/p.SPREAD).write_bytes(b'drift')
            with self.assertRaises(ValueError):p.prepare(root,REF,p.CASE)
if __name__=='__main__':unittest.main()
