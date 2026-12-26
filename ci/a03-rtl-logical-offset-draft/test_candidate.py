"""Exact failed-source preparation, real callback boundary and arithmetic checks."""
import argparse,hashlib,pathlib,subprocess as sp,tempfile
P=pathlib.Path;HERE=P(__file__).resolve().parent
BASE="3d093c8e209da4e3058379ac5f5c7ed16027f483"
PATCH=HERE/"a03-rtl-logical-offset.patch"
PATCH_SHA="54541e0fc8543b8a031f0845a4670dfa4888b3d7607b4e8940703d688c92c5f2"
PRE={"DuoReader/ReaderLayout.swift":"833e5c771e77a8924e14a6cca8bf157911d4cbecee4c0fb9b0212a460acafc06","DuoReader/ReaderScreen.swift":"c2862ccf2417c1011a910e001abb9a146b69184cbca50119c70524da2ebf8832","DuoReader/ContinuousReader.swift":"7f2ab10e93712866d06366bd3636d7e049c7f29c6a9ad0354bf66a2920c46cea"}
POST={"DuoReader/ReaderLayout.swift":"66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06","DuoReader/ReaderScreen.swift":"27538236e889cbedc3989f5ebf733b52494023aaf6ca956208edf3ac6275153e","DuoReader/ContinuousReader.swift":"fe7985d2c9726eaa1475b620423ee027bd41e8c10036a817ad0c97b8c8c56a71"}
def sha(b):return hashlib.sha256(b).hexdigest()
def main(repo):
    assert sha(PATCH.read_bytes())==PATCH_SHA
    with tempfile.TemporaryDirectory() as t:
        clone=P(t)/"repo";sp.run(["git","clone","--shared","--no-checkout",str(repo.resolve()),str(clone)],check=True,stdout=sp.DEVNULL)
        def git(*a):return sp.check_output(["git","-C",str(clone),*a])
        git("checkout","--detach",BASE)
        sp.run(["python3","-I","-B","ci/a03-geometry-host-draft/capture.py","prepare"],cwd=clone,check=True)
        paths=[x for x in (clone/"DuoReader").rglob("*") if x.is_file()]
        old={str(p.relative_to(clone)):p.read_bytes() for p in paths}
        assert all(sha(old[n])==v for n,v in PRE.items())
        git("apply","--check","--whitespace=error",str(PATCH));git("apply","--whitespace=error",str(PATCH));git("diff","--check")
        assert {n for n,v in old.items() if (clone/n).read_bytes()!=v}==set(PRE)
        assert all(sha((clone/n).read_bytes())==v for n,v in POST.items())
        for n in ("DuoReader/ReaderScreen.swift","DuoReader/ContinuousReader.swift"):
            new=(clone/n).read_bytes();prior=old[n]
            assert prior.count(b".offset(x: region.offset)")==1
            assert new==prior.replace(b".offset(x: region.offset)",b".offset(x: region.logicalOffset(rightToLeft: direction == .rightToLeft))")
        # Pure independent reproduction of observed exact x values,
        # explicitly modeling SwiftUI's logical x reversal.
        for rtl in (False,True):
            physical_min=130 if rtl else 0
            physical_max=400 if rtl else 270
            physical=(physical_min+physical_max-400)/2
            old_x=237+200+(-physical if rtl else physical)-44
            logical=-physical if rtl else physical
            fixed_x=237+200+(-logical if rtl else logical)-44
            assert old_x==328 and fixed_x==(458 if rtl else 328)
        print("PASS source-bound A03 logical offset fix and exact observed x counterexample; native geometry unverified")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("repo",type=P);a=p.parse_args();main(a.repo)
