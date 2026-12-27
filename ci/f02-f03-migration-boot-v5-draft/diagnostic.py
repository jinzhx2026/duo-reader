"""V3 exact V2 migration lifecycle; distinct runtime admission evidence only."""
import support as s,runtime_policy,boot_policy
SHA='d8a27ad7bfee20c4938762c512a9429fe0c1167c12ca636aadbb43abbb6e528b'
def derive(raw):
 s.need(s.sha(raw)==SHA,'exact V2 migration lifecycle')
 t=raw.decode();a='report=dict(schema=life.SCHEMA,run=run,commit=commit,'
 s.need(t.count(a)==1,'exact prior structural envelope')
 t=t.replace(a,'report=dict(schema=life.SCHEMA,runtimeAdmissionVersion=runtime_policy.VERSION,metalAdmissionVersion=s.METAL_VERSION,bootInventoryVersion=s.BOOT_VERSION,bootEvidence=[],run=run,commit=commit,')
 for a,z in (("life.execute_build(repo,root,out,mods,lease,manifest,report['buildLog'])","life.execute_build(repo,root,out,mods,lease,manifest,report['buildLog'],report)"),("lease.boot();apps=lease.cmd('listapps',u)","apps=boot_policy.boot(repo,lease,h,report['bootEvidence'])")):
  s.need(t.count(a)==1,'exact prior boot/runtime anchor');t=t.replace(a,z)
 return t
exec(compile(derive(s.prior_bytes('diagnostic.py',SHA)),__file__,'exec'),globals())
