"""Exact prior source reconstruction, synthetic geometry model; no actual Swift/App."""
import argparse,hashlib,importlib.util,os,re,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import fix
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path);p.add_argument('--audit-dir',type=Path);a,rest=p.parse_known_args();sys.argv=[sys.argv[0],*rest]
assert (a.repo is None)!=(a.audit_dir is None)
BASE='baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89'
PINS={'position.patch':'63864743ce853e0ef4be88b8a41ef6b3e9998dbd519952cd49f1354a2a7c58c2','source.py':'91b8f6a8754db8355f3e1f0c5173797cb3665cfb347eebdeedb7f995fd8a1bde','fixture.py':'056bce66ce3ab212e8e3964a2415bf1593d024dc85c7e190895e4f115c5865cc'}
POST='53d9fef0b366c7a3248e3ecc9027ace7f73a1675aca304ebe3afb6788d45d752';PURE_POST='d9abfc99de9de12d261051cacbcfbf51bc925bd77585aa97c452f43dce62cac7'
def sha(b):return hashlib.sha256(b).hexdigest()
class Tests(unittest.TestCase):
 def test_source_exact_and_reversible(self):
  with tempfile.TemporaryDirectory() as tmp:
   t=Path(tmp);(t/'DuoReader').mkdir();formal=(a.repo/'DuoReader/PersonalShelf.swift' if a.repo else a.audit_dir/'formal.swift').read_bytes();self.assertEqual(sha(formal),BASE);shelf=t/'DuoReader/PersonalShelf.swift';shelf.write_bytes(formal)
   for n,h in PINS.items():
    f=(a.repo/('ci/epub-resume/position.patch' if n=='position.patch' else 'ci/docx-nonzero-anchor-draft/'+n) if a.repo else a.audit_dir/n)
    raw=f.read_bytes();self.assertEqual(sha(raw),h);(t/n).write_bytes(raw)
   sp.run(['git','-C',str(t),'apply','--check','position.patch'],check=True);sp.run(['git','-C',str(t),'apply','position.patch'],check=True)
   pure=shelf.read_bytes();self.assertEqual(sha(pure),fix.PURE)
   sys.path.insert(0,str(t))
   try:
    import source
    observed=source.observe(pure)
   finally:sys.path.pop(0)
   for stmt,name in [('        picker.delegate = context.coordinator','created'),('            resolve(nil)','cancelled')]:
    indent=stmt[:len(stmt)-len(stmt.lstrip())];observed=source.once(observed,stmt,stmt+'\n'+indent+'try? Data([1]).write(to: FileManager.default.temporaryDirectory.appendingPathComponent("d09-'+name+'"), options: .atomic)')
   raw=observed.encode();self.assertEqual(sha(raw),fix.PRE)
   for old,digest in ((raw,POST),(pure,PURE_POST)):
    result=fix.transform(old);self.assertEqual(sha(result),digest);text=result.decode()
    self.assertEqual(text.replace(fix.HELPER,'').replace(fix.NEW,fix.OLD).replace(fix.NEW_END,fix.END).encode(),old)
    self.assertEqual(text.count('proxy.scrollTo(target, anchor: .top)'),old.decode().count('proxy.scrollTo(target, anchor: .top)'));self.assertIn('for _ in 0..<40',text);self.assertIn('Task.sleep(for: .milliseconds(200))',text)
    self.assertIn('pendingPositionRestore = nil\n                                requestedParagraph = nil',text)
    self.assertIn('anchor(rows, viewport, nil, em: em) == target',text)
    self.assertNotIn('keep(',fix.NEW_END);self.assertNotIn('requestedParagraph = nil',fix.NEW_END)
    block=text.split('// Begin visible reading',1)[1].split('// End visible reading',1)[0]
    if os.environ.get('F04_GEOMETRY_SWIFTC'):
     src=t/'Geometry.swift';src.write_text('import Foundation\n'+block)
     exe=t/'check';sp.run([os.environ['F04_GEOMETRY_SWIFTC'],str(src),str(Path(__file__).with_name('GeometryChecks.swift')), '-o',str(exe)],check=True)
     self.assertEqual(sp.check_output([str(exe)]).decode().strip(),'DOCX_RESTORE_GEOMETRY_CHECKS_OK')
   with self.assertRaises(ValueError):fix.transform(formal)
 def test_measured_geometry_boolean_projection(self):
  # Synthetic rectangle model of exact existing Swift anchor expression, no AX/UI claim.
  def anchor(rows,preferred=None,em=20):
   def visible(rect):
    x,y,w,h=rect
    return min(402,x+w)>max(0,x) and min(874,y+h)-max(0,y)>=min(em,h) and h>0
   if preferred is not None:return preferred if preferred in rows and visible(rows[preferred]) else None
   return min((i for i,r in rows.items() if visible(r)),default=None)
  first=(16,96.333,160,33.667);target=(16,506,365,472)
  self.assertEqual(anchor({0:first,10:target},10),10);self.assertEqual(anchor({0:first,10:target}),0)
  self.assertEqual(anchor({0:(16,-40,160,33),10:target}),10)
  self.assertEqual(anchor({9:(16,-40,365,45),10:target}),10)
  self.assertEqual(anchor({27:(16,20,365,300),28:(16,340,365,100)},28),28)
  self.assertEqual(anchor({27:(16,20,365,300),28:(16,340,365,100)}),27)
  self.assertIsNone(anchor({}));self.assertEqual(anchor({0:first}),0)
if __name__=='__main__':unittest.main()
