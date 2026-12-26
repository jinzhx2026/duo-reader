"""Read only the encrypted-receipt run log in disposable workflow; no native gate rerun."""
import base64
import json
from pathlib import Path
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import coordinator as c

def verify(root):
    a,o=c.modules(root);d=o.helper(root)
    raw=d.regular(root/c.LOG,8<<20)
    log=raw.decode(errors="replace")
    def one(p):
        matches=list(re.finditer(p,log,re.M))
        c.require(len(matches)==1,"missing/duplicate cooperative evidence")
        return matches[0]
    absence=one(r"^D09 PDF_DEADLINE_INDEPENDENT_ABSENCE_CONFIRMED$")
    strict=one(r"^D09 ORIGINAL SAMPLE GATE OK [^\n]+$")
    ledger=one(r"^D09 PDF_DEADLINE_LEDGER ([A-Za-z0-9+/=]+)$")
    ok=one(r"^D09 PDF_DEADLINE_COOPERATIVE_OK ([a-f0-9]{64})$")
    c.require(absence.start()<strict.start()<ledger.start()<ok.start(),"cooperative/strict evidence order drift")
    data=base64.b64decode(ledger.group(1),validate=True)
    c.require(0<len(data)<=a.MAX_LEDGER and data.endswith(b"\n") and c.sha(data)==ok.group(1),"ledger digest drift")
    rows=[json.loads(line,object_pairs_hook=a.unique_pairs) for line in data.decode().splitlines()]
    timeline,index,uid,denied,clean,last=a.replay(root,rows)
    phone=json.loads(d.regular(root/"citation-proof/phone.json",4096),object_pairs_hook=a.unique_pairs)
    c.require(index==len(a.PHASES) and not denied and clean and uid==a.exact_uuid(phone.get("udid"))
              and phone.get("case")==c.CASE and phone.get("runtime")==c.RUNTIME and c.native_cleanup_ok(log),
              "cooperative admission or exact receipt device drift")
    # Does not recreate actual inventory evidence; independent absence
    # check was done at runtime and marker must be present. Original native,
    # strict ledger, original binder and ciphertext checks remain mandatory.
    return True
if __name__=="__main__":verify(Path.cwd())
