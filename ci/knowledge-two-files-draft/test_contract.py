import copy
import hashlib
import json
from pathlib import Path
import plistlib
import sys
import unittest
from contract import inputs, STAGES, check_sequence, TARGET

REPO = Path(sys.argv.pop(1)).resolve()

class SyntheticOnly(unittest.TestCase):
    def setUp(self):
        self.samples = inputs(REPO)
        self.rows, self.files, self.keys = [], {}, []
        for raw,title,ext,paras in self.samples:
            d = hashlib.sha256(raw).hexdigest()
            self.keys.append("owned." + d)
            self.rows.append(dict(id=d,title=title,file=d+ext,source=None))
            self.files[d+ext] = raw
        self.sequence = {}
        for stage, positions in zip(STAGES, ((0,0),)*4 + ((0,8),(0,8),(1,8))):
            prefs = {}
            for i, ((raw,title,ext,paras), key) in enumerate(zip(self.samples,self.keys)):
                at = positions[i]
                rev = "import-1:" + key[6:]
                prefs[key+".paragraph"] = at
                prefs[key] = json.dumps(dict(page=at, paragraphCount=len(paras), visited=[0],
                   extracts=[dict(index=TARGET[i],text=paras[TARGET[i]],capturedRevision=rev,dwellRevision=rev)])).encode()
            self.sequence[stage] = (json.dumps(dict(volumes=self.rows, removed=[])).encode(), plistlib.dumps(prefs), self.files.copy())
    def edit(self, stage, index, fn):
        cat,prefs,files = self.sequence[stage]
        prefs = plistlib.loads(prefs)
        key = self.keys[index]
        row = json.loads(prefs[key]); fn(row); prefs[key] = json.dumps(row).encode()
        self.sequence[stage] = (cat,plistlib.dumps(prefs),files)
    def rejects(self):
        with self.assertRaises(ValueError):
            check_sequence(REPO,self.sequence)
    def test_positive_synthetic_only(self):
        check_sequence(REPO,self.sequence)
    def test_same_length_modified_original(self):
        f = self.sequence["epub_focus"][2]
        k = next(k for k in f if k.endswith(".txt"))
        f[k] = b"X"+f[k][1:]; self.rejects()
    def test_no_actual_dwell(self):
        self.edit("before_atlas",1,lambda r:r["extracts"][0].pop("dwellRevision")); self.rejects()
    def test_wrong_revision(self):
        self.edit("before_atlas",1,lambda r:r["extracts"][0].update(capturedRevision="stale")); self.rejects()
    def test_partial_quote(self):
        self.edit("before_atlas",1,lambda r:r["extracts"][0].update(text="灯塔")); self.rejects()
    def test_return_wrong_anchor(self):
        self.edit("epub_reader",1,lambda r:r.update(page=0)); self.rejects()
    def test_readonly_mutation(self):
        self.edit("child_focus",0,lambda r:r.update(annotations={"0":{"text":"unexpected"}})); self.rejects()
    def test_other_source_mutation(self):
        self.edit("txt_reader",1,lambda r:r.update(bookmarks=[0])); self.rejects()
    def test_duplicate_catalog(self):
        c,p,f = self.sequence["before_atlas"]
        obj = json.loads(c); obj["volumes"].append(obj["volumes"][0])
        self.sequence["before_atlas"] = (json.dumps(obj).encode(),p,f); self.rejects()
    def test_duplicate_record_field(self):
        c,p,f = self.sequence["before_atlas"]; p = plistlib.loads(p)
        k = self.keys[0]; p[k] = p[k][:-1]+b', "page":0}'
        self.sequence["before_atlas"] = (c,plistlib.dumps(p),f); self.rejects()
    def test_missing_checkpoint(self):
        self.sequence.pop("child_focus"); self.rejects()

if __name__ == "__main__":
    unittest.main()
