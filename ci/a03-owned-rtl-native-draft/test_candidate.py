"""Actual source reconstruction + synthetic AX/storage contract negatives."""
import hashlib,importlib.util,json,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
def load(name):
    p=HERE/(name+".py");s=importlib.util.spec_from_file_location("reviewed_"+name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
src=load("source");host=load("host")
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=90)
class Tests(unittest.TestCase):
    def test_exact_source_prepare(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t)/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(r)],check=True);git(r,"checkout","-q","--detach",src.BASE)
            d=r/src.DIR;d.mkdir()
            for n in ("source.py","A03OwnedRTLTests.swift","OwnedRTLHelpers.swift.in","OwnedRTLTail.swift.in","manifest.json"):(d/n).write_bytes((HERE/n).read_bytes())
            git(r,"add",src.DIR);git(r,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","offline fixture")
            ref=git(r,"rev-parse","HEAD").decode().strip()
            cmd=[sys.executable,"-I","-B",str(d/"source.py")]
            sp.run([*cmd,"check","--ref",ref],cwd=r,check=True,timeout=180)
            sp.run([*cmd,"prepare","--ref",ref],cwd=r,check=True,timeout=180)
            m=json.loads((d/"manifest.json").read_bytes())
            self.assertEqual(len(m["final"]),38)
            for n,h in m["final"].items():self.assertEqual(hashlib.sha256((r/n).read_bytes()).hexdigest(),h)
            s=(r/src.HINGE).read_text();self.assertIn('.environment(\\.layoutDirection, rtl ? .rightToLeft : .leftToRight)',s);self.assertIn('contains("-a03OwnedRTLFixture")',s);self.assertNotIn('contains("-a03GeometryFixture")',s)
            self.assertEqual((r/src.SHELF).read_text().count(".offset(x: region.logicalOffset(rightToLeft: direction == .rightToLeft))"),2)
            # Actual unchanged A06 storage functions run on synthetic isolated
            # exact byte/callback/catalog fixture, never a native claim.
            d09,functions=host.storage_functions(r,ref)
            data=Path(t)/"data";collection=data/"Library/Application Support/Collection";collection.mkdir(parents=True)
            (data/"tmp").mkdir();(data/"tmp/d09-selected").write_bytes(b"single-match")
            (data/host.CALLBACK).write_bytes(b"single-match");f=collection/(d09.DIGEST+".txt");f.write_bytes(d09.EXPECTED)
            (collection/"index.json").write_text(json.dumps({"volumes":[{"id":d09.DIGEST,"title":"OrbitHarbor","file":f.name,"source":None}]}))
            for n in ("handoff","created","dismissed"):(data/"tmp"/("d09-"+n)).write_bytes(b"\x01")
            self.assertEqual(functions["storage"](data),host.STORAGE)
            d09.successful_checks(functions["initial_checks"](data))
            f.write_bytes(b"wrong")
            with self.assertRaises(RuntimeError):functions["storage"](data)
    def test_actual_fixture_route_and_scope(self):
        text=(HERE/"A03OwnedRTLTests.swift").read_text()
        self.assertEqual(text.count('reader.launchArguments = ["-a03OwnedRTLFixture"]'),1)
        for banned in ("-reader","-nosplash","-resetFlow","-flowTest","landscapeLeft","swipeUp(","scrollBy","UserDefaults","openURL("):self.assertNotIn(banned,text)
        self.assertEqual(text.count("coordinate(withNormalizedOffset:"),1) # historical real entrance only
        self.assertIn('tap(donor.buttons["courier-export"], "export")',text);self.assertIn('pick(reader, "reader", returned: owned)',text)
        self.assertLess(text.index('pick(reader, "reader", returned: owned)'),text.index('tap(owned, "owned-rtl-read")'))
        self.assertIn('uniqueButton(reader, "owned-close").tap()',text);self.assertIn('tap(uniqueButton(reader, "owned-OrbitHarbor"), "owned-rtl-reopen")',text)
        self.assertNotIn("a06-home-desk",text);self.assertNotIn("testAsymmetricPhoneLTRAndRTL",text)
    def test_synthetic_log_strict(self):
        v=(0.,30.,400.,360.);margin=(221.,338.,88.,44.)
        rows=[]
        frames=[(173.5+i*47,320.,44.,46.) for i in range(4)]
        for name in host.AX:
            r=margin if name=="owned-tools" else frames[host.TOOLS.index(name)]
            rows.append(f"A03_OWNED_AX {name} {r} {v}")
        anchor=f"A03_OWNED_ANCHOR {host.LABEL} {(150.,60.,230.,40.)} {v}"
        stages=[f"D09 {n} {i+1}.0" for i,n in enumerate(host.STAGES)]
        stage_iter=iter(stages);row_iter=iter(rows);parts=[]
        for token in host.TOKEN_PLAN:
            if token.startswith("stage:"):parts.append(next(stage_iter))
            elif token.startswith("ax:"):parts.append(next(row_iter))
            elif token=="anchor":parts.append(anchor)
            else:parts.append("A03_OWNED_STORAGE "+json.dumps(host.STORAGE,sort_keys=True))
        log="\n".join(parts)
        self.assertEqual(host.validate_log(log)["anchors"],3)
        for bad in (log.replace(rows[0],rows[0].replace("221.0","91.0"),1),log.replace(rows[3],rows[2],1),log.replace(anchor,anchor.replace("60.0","90.0"),1),log.replace("D09 owned-rtl-reopen ","D09 owned-rtl-forged ",1),log+"\n"+rows[0],log.replace(anchor+"\n"+stages[2],stages[2]+"\n"+anchor,1),log.replace('"archive_bytes": true','"archive_bytes": false')):
            with self.subTest(bad=bad[:40]),self.assertRaises(RuntimeError):host.validate_log(bad)
if __name__=="__main__":unittest.main()
