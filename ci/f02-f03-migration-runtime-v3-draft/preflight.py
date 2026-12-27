"""V3 exact V2 pre-create phase plus confirmed-absent runtime provision."""
import support as s,runtime_policy
SHA='243ce1ec5f2f8f8bfcb884952e7d84a65348975a03db0d96af9fb4575f9b86fb'
def derive(raw):
 s.need(s.sha(raw)==SHA,'exact V2 preflight source')
 t=raw.decode();a=" runtime(run('runtimes',[*h.SIM,'list','runtimes','-j']).encode(),h)"
 s.need(t.count(a)==1,'exact V2 runtime gate')
 return t.replace(a,' runtime_policy.admit(ledger,mods,h)')
exec(compile(derive(s.prior_bytes('preflight.py',SHA)),__file__,'exec'),globals())
