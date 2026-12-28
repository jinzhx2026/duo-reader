#!/usr/bin/env python3
"""Reproduce the selected40 successor positive/negative gate with exact public refs."""
import copy, importlib.util, pathlib, sys, types, unittest
REPO=pathlib.Path(sys.argv.pop(1)).resolve()
REF="0ce7a152aefb7c9ebbeb4419d5a830e1bfd5d7be"
path=pathlib.Path(__file__).with_name("gate.py")
spec=importlib.util.spec_from_file_location("selected_gate",path)
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
def exact():
    assert g.git(REPO,"rev-parse","HEAD").decode().strip()==REF
    formal=g.load_formal(REPO,REF)
    raw=g.git(REPO,"show",REF+":"+g.BASE)
    assert g.sha(raw)==g.BASE_SHA
    old=types.ModuleType("predecessor");exec(compile(raw,g.BASE,"exec"),old.__dict__)
    _,_,source,maps=old.derive(REPO,REF)
    assert {p:g.sha(source[p]) for p in g.SUPPORT}==g.SUPPORT
    return maps,{p:source[p] for p in g.OLD},{p:g.git(REPO,"show",REF+":"+p) for p in g.PINS},formal
class GateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=exact()
    def fresh(self):return copy.deepcopy(self.data)
    def reject(self,mutation):
        args=self.fresh();mutation(*args)
        with self.assertRaises(ValueError):g.advance(*args)
    def test_positive(self):
        maps,source,host=g.advance(*self.fresh())
        self.assertEqual({k:g.mapsha(v) for k,v in maps.items()},{k:v[2] for k,v in g.MAPS.items()})
        self.assertEqual({p:g.sha(v) for p,v in source.items()},g.NEW)
        self.assertEqual(g.sha(host),g.HOST_POST)
    def test_formal_mode(self):
        self.reject(lambda m,s,i,f:f[next(iter(f))].__setitem__(0,"100755"))
    def test_stale_predecessor(self):
        self.reject(lambda m,s,i,f:m["focusMap"].__setitem__(g.C,g.NEW[g.C]))
    def test_store_source_drift(self):
        self.reject(lambda m,s,i,f:s.__setitem__(g.C,s[g.C]+b"\n"))
    def test_group_patch_drift(self):
        key=g.D10+"GROUP_IDENTITY.review.diff"
        self.reject(lambda m,s,i,f:i.__setitem__(key,i[key]+b"\n"))
    def test_missing_host(self):
        self.reject(lambda m,s,i,f:i.pop(g.HOST))
    def test_support_drift(self):
        self.reject(lambda m,s,i,f:m["fullMap"].__setitem__(g.S,"0"*64))
    def test_mixed_host_order(self):
        p=g.D10+"HOST_CHECKS.review.diff"
        self.reject(lambda m,s,i,f:i.update({p:i[g.LEGACY],g.LEGACY:i[p]}))
    def test_extra_map(self):
        self.reject(lambda m,s,i,f:m.__setitem__("extra",{}))
    def test_extra_source(self):
        self.reject(lambda m,s,i,f:s.__setitem__(g.S,b"unrelated"))
if __name__=="__main__":unittest.main()
