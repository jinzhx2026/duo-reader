"""D06 automatic language presentation consumes only current authorized fix."""
import argparse,hashlib,subprocess as sp,types,unittest
from pathlib import Path
AUDIT="e820d9648e14fcdc6cd0799c03b3daca6e1c0723";TREE="fba21739ba9c7da4d7961076cc00dd7c02429398"
SOURCE="ci/d06-current-authorization-draft/test_source.py"
AUTH="ci/d06-current-authorization-draft/authorization-projection.patch"
PINS={SOURCE:"0d8aea43a67222246cf211b89f4cfe08090155a7727590461bce857fa33cd1fa",
      AUTH:"819d79e860f93ea61e10bf7c5ede3dc59c37d6e2539b89d40a1cdb41a7b0c631"}
PRE="f7d0598062cb8e100f6cf493355d91496e4b8308bc835162abe41a39fbfc522d"
POST="cc0c16765d4cb26b264077590f8df2bc6615cbe1899c3704817061341ac620b2"
PATCH_SHA="93eba883b9d58f26e24f878cf96297aa106237270b7c3836405070622458dc1a"
RULES="e5b20bdeedf149f179cc914823b9e82bbb342a69a10134c731cd79374f676ebb"
OLD=b"    private var country: String? { locator.country ?? SourcePolicy.valid(locale.region?.identifier) }\n"
NEW=b"    private var country: String? { locator.authorizedSourceCountry ?? SourcePolicy.valid(locale.region?.identifier) }\n"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def exact(repo,p):
    f=repo/p;b=f.read_bytes()
    need(f.resolve()==f and f.stat().st_nlink==1 and sha(b)==PINS[p] and b==git(repo,"show",AUDIT+":"+p)==git(repo,"show","HEAD:"+p),"exact audited predecessor source")
    return b
def source(repo,patch):
    repo=Path(repo).resolve();head=git(repo,"rev-parse","HEAD").decode().strip()
    need(git(repo,"rev-parse",AUDIT+"^{tree}").decode().strip()==TREE,"exact D06 audit tree")
    notes=git(repo,"show",AUDIT+":ROADMAP.md")
    need(sha(notes)=="d5508011606e0ba237c12c2f50e98ed89a72251c92b598312005084f68e30ce8" and "语言单独设置".encode() in notes,"documented language independent")
    m=types.ModuleType("d06_language_prior");m.__file__=str(repo/SOURCE)
    exec(compile(exact(repo,SOURCE),m.__file__,"exec"),m.__dict__)
    _,old=m.fixture(repo,head,exact(repo,AUTH));need(sha(old)==PRE and old.count(OLD)==1,"exact selected36 policy postimage")
    need(sha(patch)==PATCH_SHA and patch.count(b"diff --git ")==1,"exact single-path presentation patch")
    new=m.apply(old,patch)
    need(sha(new)==POST and new==old.replace(OLD,NEW,1) and m.apply(new,patch,True)==old,"only reversible language fallback change")
    need(sha(m.extract(old))==RULES and m.extract(old)==m.extract(new),"exact unchanged actual pure rules")
    need("已授权的大致位置".encode() in old and "语言不改变地区".encode() in old,"actual source presentation contract")
    return old,new,m.extract(new)
def synthetic(pref,prefs,scope,fix,locale,authorized,corrected):
    # Finite ASCII language examples only: actual Swift pure fixture supplied.
    if scope=="mainland" and pref=="automatic":return "chinese"
    if pref!="automatic":return pref
    for p in prefs:
        if p=="zh":return "chinese"
        if p=="en":return "english"
    observed=fix if authorized or not corrected else None
    return "chinese" if (observed or locale)=="CN" else "all"
class Tests(unittest.TestCase):
    def test_exact_current_source(self):
        old,new,rules=source(REPO,PATCH)
        self.assertEqual(new,old.replace(OLD,NEW,1));self.assertEqual(sha(rules),RULES)
        self.assertEqual(old.count(b"authorizedSourceCountry"),3);self.assertEqual(new.count(b"authorizedSourceCountry"),4)
        self.assertIn(b"if scope == .mainland && preference == .automatic { return .chinese }",new)
        self.assertIn(b"return SourcePolicy.language(preference, preferences: Locale.preferredLanguages, country: country)",new)
    def test_synthetic_denied_language_counterexample(self):
        # Current permission projected nil, cached CN still present before delegate.
        self.assertEqual(synthetic("automatic",["ja"],"local","CN","JP",False,False),"chinese")
        self.assertEqual(synthetic("automatic",["ja"],"local","CN","JP",False,True),"all")
        # Reverse stale location must not suppress existing no-fix locale fallback.
        self.assertEqual(synthetic("automatic",["ja"],"local","JP","CN",False,False),"all")
        self.assertEqual(synthetic("automatic",["ja"],"local","JP","CN",False,True),"chinese")
    def test_synthetic_unchanged_explicit_and_preference_priority(self):
        for scope in ("local","mainland","general","us"):
            for pref in ("english","chinese","all","automatic"):
                for langs in (["en"],["zh"],["ja","en"],["ja","zh"]):
                    for authorized in (False,True):
                        self.assertEqual(synthetic(pref,langs,scope,"CN","JP",authorized,False),synthetic(pref,langs,scope,"CN","JP",authorized,True))
        for fix in (None,"CN","US","JP"):
            for locale in (None,"CN","JP"):
                self.assertEqual(synthetic("automatic",["ja"],"local",fix,locale,True,False),synthetic("automatic",["ja"],"local",fix,locale,True,True))
                self.assertEqual(synthetic("automatic",["ja"],"local",fix,locale,False,True),synthetic("automatic",["ja"],"local",None,locale,False,False))
    def test_wrong_patch_rejected(self):
        with self.assertRaises(ValueError):source(REPO,PATCH+b"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("--extract",type=Path);p.add_argument("-v",action="store_true");a=p.parse_args()
    REPO=a.repo.resolve();PATCH=(Path(__file__).resolve().parent/"language-current-fix.patch").read_bytes()
    if a.extract:
        _,_,raw=source(REPO,PATCH);out=a.extract.resolve()
        need(not out.exists() and not out.is_relative_to(REPO) and not REPO.is_relative_to(out),"fresh disjoint pure extraction")
        out.mkdir(mode=0o700);(out/"RegionRules.swift").write_bytes(raw);print("D06 LANGUAGE PURE SOURCE",sha(raw))
    else:unittest.main(argv=["test_source.py"]+(["-v"] if a.v else []))
