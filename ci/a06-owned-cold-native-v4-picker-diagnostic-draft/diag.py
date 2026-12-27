"""Distinct V4 positive gate must never treat a failure-ledger observation as pass."""
import argparse,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import source_diag as source
import failure_ledger as ledger
sys.path.insert(0,str(source.CI.parent/source.BASE))
source.exact(source.CI.parent/source.BASE/'v4.py',source.PINS['v4.py'])
import v4
MARKER='A06_REAL_FILES_COLD_APPEARANCE_V4_PICKER_DIAGNOSTIC_PASS'
original_configure=v4.configure
def configure():
 original_configure()
 v4.old.M={**source.src4.M,'fixture_sha':source.src4.FIXTURE,'final':source.NEW}
 v4.old.src.EXPERIMENT=source.EXPERIMENT
 v4.old.src.verify_generated=source.verify_generated
 v4.old.MARKER=MARKER;v4.MARKER=MARKER
v4.configure=configure
def binding(proof,run=None,commit=None):
 proof=Path(proof);log=v4.d09.evidence_file(proof/'run.log',v4.old.old.LOG_LIMIT).decode('utf8','strict')
 source.need(not any(l.startswith(ledger.PREFIX) for l in log.splitlines()),'failure-only picker ledger cannot bind positive')
 return v4.binding(proof,run,commit)
def validate(proof=v4.old.OUT,run=None,commit=None):
 original,span,precision=binding(proof,run,commit)
 print('D09 ORIGINAL SAMPLE GATE OK',v4.canonical(original),flush=True)
 print('A06 ORIGINAL SPAN PLAUSIBILITY OK',v4.canonical(span),flush=True)
 print(v4.TRACE+v4.canonical(precision),flush=True)
 print(MARKER,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('built','final','validate','verify-receipt'));p.add_argument('--ref');p.add_argument('--proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args()
 if a.mode in ('built','final'):
  source.need(a.ref is not None and a.proof is None,'exact native ref');configure();v4.old.report_built(Path.cwd(),a.ref,a.mode=='final')
 elif a.mode=='verify-receipt':
  source.need(a.proof is not None and a.run is not None and a.commit is not None,'authenticated extracted receipt identity');validate(a.proof,a.run,a.commit)
 else:
  source.need(a.proof is None and a.run is None and a.commit is None,'live preseal only');validate()
