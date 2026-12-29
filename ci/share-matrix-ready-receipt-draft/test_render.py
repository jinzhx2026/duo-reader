"""Only pinned pure functions, synthetic marker text, no app/runner/log access."""
import ast
import dataclasses
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import types
import unittest
import render

ROOT=Path(sys.argv.pop(1))
SRC=ROOT/render.MATRIX_PATH
R=json.loads((ROOT/render.ROOT_RECIPE).read_bytes())

def assignment(tree,name):
    rows=[n.value for n in tree.body if isinstance(n,ast.Assign) and any(
          isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    if len(rows)!=1:
        raise ValueError("assignment "+name)
    return rows[0]

@dataclasses.dataclass(frozen=True)
class Spec:
    filename:str
    title:str
    author:str
    digest:str
    identifiers:tuple
    read_marks:tuple

def pure(source):
    tree=ast.parse(source)
    stock_smoke=ast.parse((ROOT/"ci/share-route-draft/share_native.py").read_text())
    smoke=types.SimpleNamespace(MARKS=ast.literal_eval(assignment(stock_smoke,"MARKS")))
    env={"Spec":Spec,"DEFAULT_AUTHOR":ast.literal_eval(assignment(tree,"DEFAULT_AUTHOR")),
         "tuple":tuple,"range":range}
    # TXT fixture digest is not used by the selected pure source/marker
    # functions. Only the exact non-TXT specs are evaluated here.
    specs=assignment(tree,"SPECS")
    for key,val in zip(specs.keys,specs.values):
        name=ast.literal_eval(key)
        if name=="txt":
            # Its read markers are literal fields in the pinned source.
            vals=val.args
            assert isinstance(val,ast.Call) and len(vals)==6
            env.setdefault("SPECS",{})[name]=Spec(
                ast.literal_eval(vals[0]),ast.literal_eval(vals[1]),
                env["DEFAULT_AUTHOR"],"unused by pure functions",
                ast.literal_eval(vals[4]),ast.literal_eval(vals[5]))
            continue
        env.setdefault("SPECS",{})[name]=eval(
            compile(ast.Expression(val),str(SRC),"eval"),
            {"__builtins__":{}},env)
    env.update({"hashlib":hashlib,"Path":Path,"need":render.require,
                "PINS":ast.literal_eval(assignment(tree,"PINS")),
                "__file__":str(SRC),"CI":ROOT/"ci","json":json,"re":re,"smoke":smoke})
    permitted={"marks","replace","rewrite_test","apply_root_readiness","verify_save_root_marker"}
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in permitted]
    # Do not compile or invoke any real prepare/record/collect/validate/main.
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(SRC),"exec"),env)
    return env

class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior=SRC.read_text()
        cls.post=render.render(ROOT)
        cls.old=pure(cls.prior)
        cls.new=pure(cls.post)
        cls.test=(ROOT/"ci/share-route-draft/NativeShareTests.swift").read_text()

    def test_exact_candidate_and_inverse(self):
        self.assertEqual(render.blob(self.post),"18aba6af8e459887734929992098315ae95b1993")
        self.assertEqual(render.apply(self.post,render.EDITS,True),self.prior)
        self.assertEqual(render.blob(self.prior),"643394600123f165fea207edffd337340985b742")
        # Preserve every unmodified function and original validation body
        # apart from the one additional guard.
        functions=lambda s:{n.name:ast.dump(n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
        before,after=functions(self.prior),functions(self.post)
        changed={k for k in before if before[k]!=after[k]}
        self.assertEqual(changed,{"marks","rewrite_test","validate"})
        self.assertEqual(set(after)-set(before),{"verify_save_root_marker","apply_root_readiness"})

    def test_rewrite_exact_formats(self):
        for fmt,pins in R["formats"].items():
            with self.subTest(fmt=fmt):
                old=self.old["rewrite_test"](self.test,fmt)
                new=self.new["rewrite_test"](self.test,fmt)
                self.assertEqual(render.blob(old),pins["input_sha"])
                self.assertEqual(render.blob(new),pins["output_sha"])
                self.assertNotEqual(old,new)
                self.assertEqual(new.count('mark("save-root")'),1)
                self.assertEqual(new.count("guard saveRoot(donor) else { return }"),2)

    def test_all_marker_projections(self):
        for fmt in ("txt","epub","pdf","docx"):
            for route in ("share","open"):
                with self.subTest(fmt=fmt,route=route):
                    prior=self.old["marks"](route,fmt)
                    result=self.new["marks"](route,fmt)
                    if fmt=="txt":
                        self.assertEqual(result,prior)
                    else:
                        self.assertEqual(result.count("save-root"),1)
                        self.assertEqual(tuple(x for x in result if x!="save-root"),prior)
                        self.assertLess(result.index("export"),result.index("save-root"))
                        self.assertLess(result.index("save-root"),result.index("save"))

    def test_txt_source_and_existing_receipt_unchanged(self):
        self.assertEqual(self.old["rewrite_test"](self.test,"txt"),self.new["rewrite_test"](self.test,"txt"))
        self.assertEqual(self.new["rewrite_test"](self.test,"txt"),self.test)
        self.new["verify_save_root_marker"]("historical TXT, no root marker","txt")

    def test_exact_stage_positive_and_refusals(self):
        valid="pre\nD09 export 1790000000.1\nD09 save-root 1790000000.2\nD09 save 1790000000.3\npost\n"
        mutations={
            "missing":valid.replace("D09 save-root 1790000000.2\n",""),
            "duplicate":valid.replace("D09 save-root 1790000000.2\n","D09 save-root 1790000000.2\nD09 save-root 1790000000.2\n"),
            "out of order":valid.replace("D09 export 1790000000.1\nD09 save-root 1790000000.2","D09 save-root 1790000000.2\nD09 export 1790000000.1"),
            "after save":valid.replace("D09 save-root 1790000000.2\nD09 save 1790000000.3","D09 save 1790000000.3\nD09 save-root 1790000000.2"),
            "substring":valid.replace("D09 save-root","hierarchy says D09 save-root"),
            "hierarchy":valid.replace("D09 save-root 1790000000.2","D09 save-root hierarchy 1790000000.2"),
            "wrong stage":valid.replace("D09 save-root","D09 save-rootish"),
            "not timestamp":valid.replace("1790000000.2","NaN"),
            "extra data":valid.replace("1790000000.2","1790000000.2 duplicate"),
            "missing export":valid.replace("D09 export 1790000000.1\n",""),
            "duplicate save":valid.replace("post","D09 save 1790000000.4\npost"),
            "wrong route-only root":valid.replace("D09 save-root","D09 files-root")
        }
        for fmt in ("epub","pdf","docx"):
            with self.subTest(fmt=fmt):
                self.new["verify_save_root_marker"](valid,fmt)
                self.new["verify_save_root_marker"](valid.replace("\n","\r\n"),fmt)
                for why,bad in mutations.items():
                    with self.subTest(why=why):
                        with self.assertRaises(ValueError):
                            self.new["verify_save_root_marker"](bad,fmt)

    def test_source_and_recipe_mutations_refused(self):
        old=self.old["rewrite_test"](self.test,"epub")
        with self.assertRaisesRegex(ValueError,"pre-readiness"):
            self.new["apply_root_readiness"](old+"\n","epub")
        with tempfile.TemporaryDirectory() as d:
            bogus=Path(d)
            recipe=bogus/"share-matrix-root-readiness-draft/recipe.json"
            recipe.parent.mkdir()
            recipe.write_bytes((ROOT/render.ROOT_RECIPE).read_bytes()+b" ")
            prior=self.new["CI"]
            try:
                self.new["CI"]=bogus
                with self.assertRaisesRegex(ValueError,"recipe drift"):
                    self.new["apply_root_readiness"](old,"epub")
                recipe.unlink()
                with self.assertRaisesRegex(ValueError,"recipe identity"):
                    self.new["apply_root_readiness"](old,"epub")
            finally:
                self.new["CI"]=prior

if __name__=="__main__":
    unittest.main(verbosity=2)
