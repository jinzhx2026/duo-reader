"""Dormant exact synthetic Word source + descriptor/pending store integration.""" 
import argparse, hashlib, json, subprocess, sys
from pathlib import Path

BASE="c30c587b2da6c59f289ae9d937a1f55b44db6c1b"
TREE="6b91a18dfdf538e52d84b5ad611dfea25d444e5f"
DONOR_BASE="cced1c9c4f49d03d02eed122964544a70c40f998"
PATH="ci/docx-embedding-word-core-draft/"
D04="ci/d04-strict-admission-rejection-draft/"
PINS={
    PATH+"prepare.py":"02a11f684a7661bc781b7236ea738dcff697e285",
    PATH+"WordEmbeddingCoreFixtures.swift":"771271a79e2acfdf63f1c54a73789cedb5bcc101",
    D04+"StrictCopiedSourceRead.swift":"4b7c1c51349b8e8020d0239fe79896d91d2b3807",
    D04+"PendingFixtureStore.swift":"953c8c590c119844386b3a09257f40c61e3d8d7a",
    D04+"STRICT_COPY_CAPTURE.pins.json":"73afd19862c0550d2ceb9d12b11b62bbbaa07a6e",
}
FIXTURE_SHA="3e4a3854ff3f8619dc574d466935eeb0095c00db"

def need(ok,label):
    if not ok: raise ValueError(label)

def blob(raw):
    return hashlib.sha1(("blob %d"%len(raw)).encode("ascii")+b"\0"+raw).hexdigest()

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("repo",type=Path)
    cli.add_argument("out",type=Path)
    a=cli.parse_args()
    repo=a.repo.resolve(strict=True)
    out=a.out.resolve()
    need(not out.exists() and not out.is_relative_to(repo),"fresh private outside checkout")
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=15)
    need(git("rev-parse",BASE+"^{commit}").decode().strip()==BASE,"exact commit")
    need(git("rev-parse",BASE+"^{tree}").decode().strip()==TREE,"exact tree")
    need(git("rev-parse",DONOR_BASE+"^{commit}").decode().strip()==DONOR_BASE,"exact donor base")
    def get(path):
        raw=git("show",BASE+":"+path)
        need(blob(raw)==PINS[path],"input pin")
        return raw
    sources={p:get(p) for p in PINS}
    fixture=(Path(__file__).resolve().parent/"StrictCopiedWordAdmissionChecks.swift").read_bytes()
    need(blob(fixture)==FIXTURE_SHA,"exact appended fixture")
    out.mkdir(mode=0o700)
    scripts=out/"donor-script"; scripts.mkdir(mode=0o700)
    for name in ["prepare.py","WordEmbeddingCoreFixtures.swift"]:
        (scripts/name).write_bytes(sources[PATH+name])
    old=out/"donor"
    r=subprocess.run([sys.executable,"-I","-B",str(scripts/"prepare.py"),str(repo),str(old)],
                     cwd=out,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=100)
    need(r.returncode==0 and r.stdout==b"DOCX WORD EMBEDDING SOURCE AND SYNTHETIC ZIP VERIFIED\n" and not r.stderr,"exact donor preparation")
    candidate=(old/"candidate.swift").read_bytes()
    old_fixture=sources[PATH+"WordEmbeddingCoreFixtures.swift"]
    suffix=b"\n"+old_fixture
    need(candidate.endswith(suffix) and candidate.count(suffix)==1,"exact prior appended fixture")
    core=candidate[:-len(suffix)]
    need(b"private enum WordPackage {" in core and b"strictEmbeddingPathCase" in core,"actual candidate core")
    need(b"import ZIPFoundation" not in core and b"CommandLine.arguments" not in core,"library compile boundary")
    (out/"WordCoreWithStageChecks.swift").write_bytes(core+b"\n"+fixture)
    for name in ["StrictCopiedSourceRead.swift","PendingFixtureStore.swift"]:
        (out/name).write_bytes(sources[D04+name])
    for name in ["original.docx","alias.docx","expected.json","module.modulemap"]:
        (out/name).write_bytes((old/name).read_bytes())
    original=(out/"original.docx").read_bytes()
    alias=(out/"alias.docx").read_bytes()
    need(len(original)==837195 and hashlib.sha256(original).hexdigest()=="19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486","same original")
    need(alias!=original and len(alias)<8<<20,"same deterministic synthetic alias")
    print("D04 STRICT COPIED WORD SOURCE VERIFIED")
if __name__=="__main__": main()
