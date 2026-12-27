"""Numeric-only exact prior source-gate independence, no private original or native."""
import hashlib,struct,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();REF='ee6597b9023e0be69fea807902d612cfa8a812cf';TREE='1a1c07afcd17f34d28d1642a0a1dc1836188bb17'
PINS={'ci/epub-targeted-resume-draft/target.py':'e0072493beebae261138c00d08f7a3810ec58502f526386fe8683c3d4562782d','ci/original_sample_table.py':'85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5','ci/epub16-prequit-witness-draft/closure.py':'65f17025905abc152bbdc80d65f615ef4896473816ad8f7fa1b79cb68c1acd12','ci/epub16-prequit-receipt-draft/receipt.py':'46443bfef4bcd5edaf5350623e6c551220fb7c293c90f16c4042979585e21351'}
def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*a],timeout=120)
def module(n):
    raw=git('show',REF+':'+n);assert hashlib.sha256(raw).hexdigest()==PINS[n];m=types.ModuleType('exact_audit_'+Path(n).stem);m.__file__=str(REPO/n);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
T=module('ci/epub-targeted-resume-draft/target.py');G=module('ci/original_sample_table.py')
def box(k,v):return struct.pack('>I4s',len(v)+8,k)+v
def full(k,v):return box(k,b'\0'*4+v)
def synthetic_original(n=1062,duplicate=True):
    # Synthetic MP4 metadata only; not the actual original file or UI. A
    # single duplicate decode-order composition sample is intentionally built.
    scale=600;delta=30;visual=bytearray(78);struct.pack_into('>HH',visual,24,1206,2622)
    stsd=full(b'stsd',struct.pack('>I',1)+box(b'hvc1',visual));stsz=full(b'stsz',struct.pack('>II',1,n));stts=full(b'stts',struct.pack('>III',1,n,delta))
    mdhd=full(b'mdhd',struct.pack('>IIII',0,0,scale,n*delta)+b'\0'*4);hdlr=full(b'hdlr',b'\0'*4+b'vide'+b'\0'*12)
    ctts=full(b'ctts',struct.pack('>I',n)+b''.join(struct.pack('>Ii',1,-delta if i==1 else 0) for i in range(n))) if duplicate else b''
    return box(b'mdat',b'x'*n)+box(b'moov',box(b'trak',box(b'mdia',mdhd+hdlr+box(b'minf',box(b'stbl',stsd+stsz+stts+ctts)))))
class Tests(unittest.TestCase):
    def test_exact_recent_actual_source_pins(self):
        self.assertEqual(git('show','-s','--format=%T',REF).decode().strip(),TREE)
        for n,h in PINS.items():self.assertEqual(hashlib.sha256(git('show',REF+':'+n)).hexdigest(),h)
    def test_span_deficit_not_cured_by_late_final_witness_or_stop(self):
        rows=list(zip(T.STAGES,[10.,20.,25.,30.,40.,41.,50.,51.,52.,60.,61.,62.,94.,95.]));required=53.957120895;release=45.;end=release+required+2
        def events(stop):return [dict(clip=T.STEM,phase=p,epoch=x,**k) for p,x,k in zip(('request','ready','released','result','stop','original'),(43.,44.,release,end+.1,stop,stop+.1),(dict(runner=42.),{},{},dict(runner=end),{},{}))]
        for stop in (end+2,end+8,end+40):
            with self.assertRaisesRegex(ValueError,'capture span'):T.interval(rows,events(stop),[0.,4.2816667,50.855])
        self.assertAlmostEqual(required-50.855,3.102120895,places=9)
        self.assertEqual(T.interval(rows,events(end+8),[0.,4.2816667,55.])['captureSpan'],55.)
    def test_raw_duplicate_independent_of_span_and_decoder_completion(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'synthetic.mp4';p.write_bytes(synthetic_original());before=p.read_bytes();table=G.read(p);self.assertEqual((table['count'],len(set(table['compositionPTS']))),(1062,1061))
            for decoded in ([i*.05 for i in range(1061)],[i*.05 for i in range(1062)]):
                with self.assertRaisesRegex(RuntimeError,'duplicate original encoded presentation timestamps'):G.verify(p,decoded,[1206,2622],hevc=True)
            self.assertEqual(p.read_bytes(),before)
    def test_omission_rejected_even_if_unique_table(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'synthetic.mp4';p.write_bytes(synthetic_original(duplicate=False));self.assertEqual(G.verify(p,[i*.05 for i in range(1062)],[1206,2622],hevc=True)['count'],1062)
            with self.assertRaisesRegex(RuntimeError,'native decode omitted original encoded samples'):G.verify(p,[i*.05 for i in range(1061)],[1206,2622],hevc=True)
if __name__=='__main__':unittest.main()
