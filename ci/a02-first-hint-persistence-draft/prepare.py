"""Exact same36 A02 first mounted hint admission and persistent seen flag; dormant."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp
from pathlib import Path
DIR="ci/a02-first-hint-persistence-draft";PATCH=DIR+"/a02-first-hint-after36.patch";FIXTURE=DIR+"/PaperHintChecks.swift"
BASE="ci/combined36-purge-filelist-draft/run.py";BASE_SHA="727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75"
COMPILED="78e94919ff2500b96f36e271248faf99b0763621";COMPILED_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
OLD_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f";NEW_MAP="cd3c8fb3484e096e80addd13103289b5bbcc73d54b1e420d736c4d55f809d5f7"
PRODUCT="DuoReader/PaperTools.swift";PRE="c41520a086601fdf4e093d54c8b34255c8a84765ac4bb23a0135482bd3d5f9ed";POST="eda15c4ff424950f7c1de4e32a7ba389d2ca416d7fafac31af51864be0be18a0"
PATCH_SHA="975a819c816df3dd28e5392292b2057afbffea00d1ecb28af1edec6f3218c3bf";FIXTURE_SHA="f50408bd4b2f0f85868ab27d4ad58822e1b854e3a1a48b620504dd7b47dbef56"
POLICY_SHA="6810f31fae5b803b935a325c0cc8cb7c11178af35c0bda869f085b13a185b7d9"
SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
SUPPORT={"DuoReader/ReaderScreen.swift":"0a15a1036836b55a3dc5cb0a2e9c6a5e1bd3817b12302615e7de412ae2174b91","DuoReader/ContinuousReader.swift":"b457289f3fe1c0f7e5afcbaac1e07c77eab3c0512ba16db127d4952dd72c6757","DuoReader/PersonalShelf.swift":"088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059"}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=90)
def regular(root,path):
    p=root/path;s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and stat.S_IMODE(s.st_mode) in (0o600,0o644),"unsafe exact source "+path)
    return p.read_bytes()
def pin(root,ref,path,want):
    raw=regular(root,path);need(sha(raw)==want and git(root,"ls-tree",ref,"--",path).startswith(b"100644 blob ") and raw==git(root,"show",ref+":"+path),"exact committed input "+path);return raw
def reconstruct(root,ref):
    root=Path(root).resolve()
    need(root==Path.cwd().resolve() and re.fullmatch("[0-9a-f]{40}",ref) and git(root,"rev-parse","HEAD").decode().strip()==ref and sp.run(["git","-C",str(root),"symbolic-ref","-q","HEAD"],capture_output=True).returncode==1,"exact detached ref")
    need(git(root,"rev-parse",COMPILED+"^{tree}").decode().strip()==COMPILED_TREE,"actual prior compile tree");git(root,"merge-base","--is-ancestor",COMPILED,ref)
    pin(root,ref,BASE,BASE_SHA)
    spec=importlib.util.spec_from_file_location("a02_actual36",root/BASE);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    runner,c,third,prior,old,follow,manifest,finalmap,g,first,filelist=m.load(root,ref);initial,final=follow.reconstruct(root,ref)
    hashes={n:sha(b) for n,b in final.items()}
    need(len(initial)==len(final)==36 and hashes==finalmap and mapsha(hashes)==OLD_MAP and hashes[PRODUCT]==PRE,"actual prior complete36")
    need(all(hashes[n]==h for n,h in SUPPORT.items()),"three existing mode callers unchanged")
    expected={**hashes,PRODUCT:POST};need(mapsha(expected)==NEW_MAP,"exact same36 successor")
    return root,old,follow,g,initial,final,expected
def extract_bytes(raw):
    need(sha(raw)==POST,"exact actual A02 postimage")
    code=re.search(rb"(?m)^enum PaperHintAdmission \{\n    static func canStart\(introduced: Bool, seen: Bool\) -> Bool \{\n        !introduced && !seen\n    \}\n\}",raw)
    need(code is not None and raw.count(b"enum PaperHintAdmission")==1 and sha(code.group())==POLICY_SHA,"exact policy extract")
    return code.group()
def verify(root,ref):
    root,old,follow,g,initial,final,expected=reconstruct(root,ref)
    names=lambda raw:set(raw.decode().rstrip(chr(0)).split(chr(0)))-{""}
    tracked={n for n,b in initial.items() if b is not None};extra=set(initial)-tracked
    need(names(git(root,"diff","--no-ext-diff","--name-only","-z",ref,"--",*SCOPE))==tracked and names(git(root,"ls-files","--others","-z","--",*SCOPE))==extra,"same36 exact source scope")
    need({n:sha(regular(root,n)) for n in expected}==expected and all(stat.S_IMODE((root/n).stat().st_mode)==0o644 for n in expected),"all same36 exact bytes")
    need(sha(extract_bytes(regular(root,PRODUCT)))==POLICY_SHA,"exact policy")
    git(root,"diff","--check")
    return dict(version="A02-FIRST-HINT-PERSISTENCE-1",ref=ref,previousCompile=COMPILED,sourcePaths=36,map=NEW_MAP,changed={PRODUCT:POST},actualExtractSHA256=POLICY_SHA)
def prepare(root,ref):
    root,old,follow,g,initial,final,expected=reconstruct(root,ref);old.verify_prepared(root,ref,follow,g)
    pin(root,ref,PATCH,PATCH_SHA);pin(root,ref,FIXTURE,FIXTURE_SHA)
    names={x.split(b"\t",2)[2].decode() for x in git(root,"apply","--numstat","-z",PATCH).split(b"\0") if x}
    need(names=={PRODUCT},"one existing PaperTools path")
    git(root,"apply","--check","--whitespace=error",PATCH);git(root,"apply","--whitespace=error",PATCH);(root/PRODUCT).chmod(0o644)
    return verify(root,ref)
def extract(root,ref,out):
    verify(root,ref);root=Path(root).resolve();out=Path(out).resolve()
    need(not out.exists() and not root.is_relative_to(out) and not out.is_relative_to(root),"fresh external host fixture")
    raw=extract_bytes(regular(root,PRODUCT));fixture=pin(root,ref,FIXTURE,FIXTURE_SHA)
    out.mkdir(mode=0o700)
    for name,b in (("PaperHintAdmission.swift",raw),("PaperHintChecks.swift",fixture)):
        with (out/name).open("xb") as f:f.write(b)
    return dict(policy=sha(raw),fixture=sha(fixture))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify","extract"));p.add_argument("--ref",required=True);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.mode=="extract":need(a.out is not None,"fresh external folder");result=extract(Path.cwd(),a.ref,a.out)
    else:need(a.out is None,"unexpected output");result=(prepare if a.mode=="prepare" else verify)(Path.cwd(),a.ref)
    print(json.dumps(result,sort_keys=True))
