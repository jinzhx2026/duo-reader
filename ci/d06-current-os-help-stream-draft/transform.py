"""Exact narrow sender/receiver correction for actual simctl help stderr."""
import hashlib
from pathlib import Path
BASE='ci/d06-current-os-revoke-native-draft'
PINS={'transaction.py':'7b524eaa898b2ef230873514895f64fe03c00d2acf6698ff135cc6f03c12a2d8','replay.py':'7f675a270329da2833f027b6b8f6cc0d41212e44e9dc50d45fd9c8b6fe078d47'}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def once(s,a,b):
 need(s.count(a)==1,'exact source anchor');return s.replace(a,b)
def derive(name,raw):
 need(sha(raw)==PINS[name],'exact historic preimage')
 s=raw.decode()
 if name=='transaction.py':
  s=once(s,'def revoke_args(m,device):','''def help_stream(stdout,stderr):
 # Actual Apple 27.3 help returned success with text on stderr. Admit only
 # one complete nonempty stream; never concatenate or ignore other output.
 s.need(type(stdout) is bytes and type(stderr) is bytes and bool(stdout)!=bool(stderr),'exact single privacy help stream')
 return stdout if stdout else stderr
def checked_help(m,rows):
 command(m,'privacy-help',HELP,45,rows)
 r=rows[-1]
 return help_ok(help_stream(m.h.unblob(r['stdout']),m.h.unblob(r['stderr'])))
def revoke_args(m,device):''')
  s=once(s," help_ok(command(m,'privacy-help',HELP,45,rows))"," checked_help(m,rows)")
  s=once(s," help_ok(command(m,'privacy-help',HELP,45,record['commands']))"," checked_help(m,record['commands'])")
 else:
  s=once(s,"t.help_ok(raw('privacy-help'))","t.help_ok(t.help_stream(raw('privacy-help'),m.h.unblob(by['privacy-help']['stderr'])))")
  s=once(s,"t.help_ok(m.h.unblob(by['privacy-help']['stdout']))","t.help_ok(t.help_stream(m.h.unblob(by['privacy-help']['stdout']),m.h.unblob(by['privacy-help']['stderr'])))")
 return s.encode()
def rows(repo):return {n:derive(n,(Path(repo)/BASE/n).read_bytes()) for n in PINS}
