"""Distinct corrected combined37 A05/A09/C/E02 new4 strict compile outer, dormant."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR="ci/combined37-a05-a09-c-e02-compile-draft"
OLD="ci/combined36-purge-filelist-draft"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_PARENT="92a5cc2257dfb3f961ef26aa3b45509b243d1e57"
TEMPLATE=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
TEMPLATE_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
ACTUAL_MESSAGE="Compile combined 36 cue-cleared paths and exact SwiftFileList records [duo-combined36-d04-purge-exact-filelist]"
FREEZE="912e318a02e55186644d8e95a3070b75edc7b061";TREE="071ba86f0fdc7206937dcc96574fe7748d36d039"
INDIVIDUAL="072bda5992d480102ea73c7c31cc1d7041792131";INDIVIDUAL_TREE="70f8e27b873ece16d973ade623a5a1bc3dd3bc8c"
A_SOURCE="a85cd87f08fc307311276a97049c892d3ae426cd";A_TREE="66dfea528dae67540a231495d8f22e92a5b7ced6"
CE_SOURCE="a3bf8f829c2edda2188b4dcc9be638b06fb7a265";CE_TREE="4c323661b21cadf09998e5fa5ac7817d2c0b028d"
NEW=".github/workflows/duo-combined37-a05-a09-c-e02-strict-compile.yml"
MESSAGE="Compile exact combined 37 A05 A09 C E02 paths and four dependency-closed new host fixtures [duo-combined37-a05-a09-c-e02-strict-compile]"
MARKER="COMBINED37_A05_A09_C_E02_NEW4_AND_STRICT_APP_OK"
CHECK="COMBINED37_A05_A09_C_E02_SOURCE_REGRESSIONS_OK"
PREP="COMBINED37_A05_A09_C_E02_SOURCE_ONLY_OK"
HOST_MARKERS=("A05_SYSTEM_RESTORE_ROUTE_HOST_OK","A09_FIXED_TRAIL_ACTUAL_CAPTION_OK","PARALLEL_MEDIA_ADMISSION_HOST_OK","E02_CURATED_EXACT_ORIGINAL_QUOTE_HOST_OK")
HOSTS=("A05","A09","C-PARALLEL","E02")
DEPTH=512
PACKAGES={
 "ci/a05-system-restore-draft":(A_SOURCE,A_TREE),
 "ci/a09-fixed-trail-draft":(A_SOURCE,A_TREE),
 "ci/c-parallel-media-draft":(CE_SOURCE,CE_TREE),
 "ci/e02-original-quote-draft":(CE_SOURCE,CE_TREE),
 "ci/a05-system-restore-36-compile-draft":(INDIVIDUAL,INDIVIDUAL_TREE),
 "ci/a09-fixed-trail-36-compile-draft":(INDIVIDUAL,INDIVIDUAL_TREE),
 "ci/c-parallel-media-36-compile-draft":(INDIVIDUAL,INDIVIDUAL_TREE),
 "ci/e02-original-37-compile-draft":(INDIVIDUAL,INDIVIDUAL_TREE),
 DIR:(FREEZE,TREE),
}
# Historical formal preimages, not claims that these are the patched
# host inputs. The actual full-source prepared layout/window/record
# are independently SHA checked by the corrected grouped runner.
FORMAL_SUPPORT={
 "DuoReader/HingeBookWindow.swift":"8770c001807f378f4c3aa0506c2f7a612a46d8e9a63dde2e637dbda2ea7d301b",
 "DuoReader/ReaderLayout.swift":"bbbb19ece7feccdeda32f6e30ef46f73dc7691626114ea06693daf724d857e54",
 "DuoReader/ReadingWindow.swift":"283af67148adc1935d3647b3dd2e8d05cf2cd2c711884a03e42c03f7d421a462",
 "DuoReader/ReadingRecord.swift":"40c79d5555da9e434909d1d8bac2b9c154ac77b8a302c0487e07d2e133402061",
 "DuoReader/KnowledgeMap.swift":"ad7b7358975323ad6112708fa11fbe97949d771b8bdad82bba44912d4732dfa1",
}
PINS={
 TEMPLATE:TEMPLATE_SHA,
 **FORMAL_SUPPORT,
 "ci/a05-system-restore-36-compile-draft/README.md":"6873a1dbf108c8ea5de35b21edbb10f38931847706d5b7d9e51271a2d6633aa4",
 "ci/a05-system-restore-36-compile-draft/run.py":"5250b808b92ff8d1f2d51c014e3aca61a61a691ba9155610e04c6821878e495c",
 "ci/a05-system-restore-36-compile-draft/test_run.py":"94a9e7715c0d854c23f886ee87faef1422932173b7e9cdc59db6323e0547e30c",
 "ci/a05-system-restore-draft/Fixture.swift.in":"e5e8fe77b082adac60e3b9c926d31617eda6ce1e2ff9eaf5c28e9d73427f1e4c",
 "ci/a05-system-restore-draft/README.md":"75867d161597c47e5a68fb020b4e958b16b1848bb922a7efd01e3f38acbc5347",
 "ci/a05-system-restore-draft/check.py":"91ad44a5332a4bc80da91b080e30ba8d6a73461d2de1e8e19c0d074dd4ee35cf",
 "ci/a05-system-restore-draft/manifest.json":"826d5a7425b90c9fba0c73fa88d2666d4c374c1d41e8b8e93195513c9cdd9029",
 "ci/a05-system-restore-draft/restore.patch":"87fd70767f09677ee5ffd92e892cb2dab99aeacfdf40ec0cae6c49ecd29b0412",
 "ci/a05-system-restore-draft/test_check.py":"4cb7886608441c7d22a1fa3d6f02ca59d659b1b288eb633777a9653378432410",
 "ci/a09-fixed-trail-36-compile-draft/README.md":"5115ff31aad9e74096240f04ad012d02e96faa3e1b888520b22146e1cfcad80d",
 "ci/a09-fixed-trail-36-compile-draft/run.py":"b375bf83f7a684196f29bebc776388a36d657c24c51cba7e981b24aeaad25ed1",
 "ci/a09-fixed-trail-36-compile-draft/test_run.py":"da92279368035d8dcc69cddb4f8a69fa7b8482034cb488c7f762cee82b9f50ca",
 "ci/a09-fixed-trail-draft/Fixture.swift.in":"2a184ebead909bf6455af80c8acfd902aae9a18eb856522f93e877eb27fa8047",
 "ci/a09-fixed-trail-draft/README.md":"967299688a07cd334c40a79ab43b86cf775127f266afe64db80e27a2afa5d9ac",
 "ci/a09-fixed-trail-draft/check.py":"fa6f4375a86328761638d2ca7054d4f52cad9f3b620c2d22133ccfa9dd1f8ab6",
 "ci/a09-fixed-trail-draft/fixed-trail-caption.patch":"3a75e936334db52cfb67bdbe6716e0cf59ac169c783912c1f70a8f701f6de393",
 "ci/a09-fixed-trail-draft/manifest.json":"269e652f72bca1f49e5d05cbd962583173092c9a9042c8f9e06294b7cfbe52f6",
 "ci/a09-fixed-trail-draft/test_check.py":"e80cbcc9bdc491535961162235bdf77f87d89e20ac9b20c7504a4c2a6968aa8e",
 "ci/c-parallel-media-36-compile-draft/README.md":"1c835ad48a8c920f2b09249d88b8d672d6914a35e6adeb0d0b072bc5aeb38d8d",
 "ci/c-parallel-media-36-compile-draft/run.py":"cee7deeb95ffdb5a6b65a52d6a11cb910ce1b62c259095518acc09aef9f3ac73",
 "ci/c-parallel-media-36-compile-draft/test_run.py":"50a92df816a6f9fda95b1dcbf357ad4504a071de9396d6c2bc884b633e7d4b6a",
 "ci/c-parallel-media-draft/ParallelMediaCheck.swift.in":"65219b9a24009cd0bc8a9f80fa2eaf2ad604259af101d2a6f3d485818b4ac191",
 "ci/c-parallel-media-draft/README.md":"c9f5efbf4d166bf26cbe4591f128df7cc45c94e605185cd8be50dedd478ce351",
 "ci/c-parallel-media-draft/check.py":"a1ee7443a0154504c133463200ef92800d3d843383c58fdb4756085aad316385",
 "ci/c-parallel-media-draft/manifest.json":"ee27cd173ee20e0a91c41aafd1639a41770b087ea56ca5fc0479f0dedd48aab3",
 "ci/c-parallel-media-draft/parallel-media-after36.patch":"3173b6d31173de46b82bf30b7ddd5f78f072e2b432c0d9cd06cbb1f79805ff9b",
 "ci/c-parallel-media-draft/test_source.py":"2fb5de00a398801fd08d24d9601620b44c03fe7bb5be5ed4cda23c38eba58ab1",
 "ci/combined37-a05-a09-c-e02-compile-draft/README.md":"d969a7b5eb80769c3666a23c32d862fb0902372c22d202493691b79c1c10b33f",
 "ci/combined37-a05-a09-c-e02-compile-draft/run.py":"31787678b4653ed736e89ea23e4656aae922cdf76f0035079d9efcf7d84c3301",
 "ci/combined37-a05-a09-c-e02-compile-draft/test_run.py":"e4476a1124f111be637d9e5fe10f7c7310a00c0db2dbeb3ca732bb2044b3b5b2",
 "ci/e02-original-37-compile-draft/README.md":"9f68701cc2b3f09e20f403211c0f8b348d3f76fc60e7e2e926bc7f449c486f20",
 "ci/e02-original-37-compile-draft/run.py":"f99d924158a7f82eb5ef3f672403add5da43d6955fc82818ffa6c8f78f0985d8",
 "ci/e02-original-37-compile-draft/test_run.py":"2bb9b5786767fbcf482fef74cfe6401c9daaa57dff137432f5f8e64c777876e4",
 "ci/e02-original-quote-draft/OriginalQuoteTests.swift":"4269b0634ed960fab9c17c375fab7391be4539787f0b050cebaf535172d26715",
 "ci/e02-original-quote-draft/README.md":"a645a96f82d7bd548e8b2266d5c2774ef4ec1c88a9c6ad80c8d20cfe20f7cd09",
 "ci/e02-original-quote-draft/check.py":"fb8cca404cbc7623af35a794832e5d0790bfab519745c4cf7f0f31603e66ef29",
 "ci/e02-original-quote-draft/exact-quote.patch":"ec7b8a4138c57de5ef83f987415f6038a29c4d293342ec2ac9de2afa23a3d0c9",
 "ci/e02-original-quote-draft/manifest.json":"f697455309095826e0abdbf5f3d5c5870df6eca86dc9d2a913fdc35e7d38baba",
 "ci/e02-original-quote-draft/test_source.py":"6d62604f8e7d08423f5501755c36c22ce2d9b3c3bdba4dedd3cb195c31339c45",
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)
def blob(ref,p):
    row=git("ls-tree","-z",ref,"--",p)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",row) is not None,"unsafe input "+p)
    return git("show",ref+":"+p)
def once(t,a,b,count=1):
    need(t.count(a)==count,"exact actual template drift "+a[:70]);return t.replace(a,b)
def splitblock(t,start,end):
    need(t.count(start)==t.count(end)==1,"exact template block");a=t.index(start)+len(start);b=t.index(end,a)
    return t[:a],t[a:b],t[b:]
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    need(not git("ls-tree",parent,"--",NEW),"new combined37 workflow already exists")
    for ref,tree in dict(((ACTUAL,ACTUAL_TREE),*PACKAGES.values())).items():
        need(git("rev-parse",ref+"^{tree}").decode().strip()==tree,"exact freeze tree")
        git("merge-base","--is-ancestor",ref,parent)
    need(not git("diff","--name-only","1cede001a6f0767e31b81f4980e47b206ff31c60",parent,"--","DuoReader","DuoReaderUITests","Config","Share","project.yml"),"formal scope drift")
    raw=blob(ACTUAL,TEMPLATE);need(sha(raw)==TEMPLATE_SHA,"actual successful template identity")
    t=raw.decode()
    a,body,b=splitblock(t,"          cat > ../inputs <<'END'","          END\n          printf")
    pins={}
    rows=body.strip("\n").splitlines()
    need(len(rows)==126,"exact prior actual 126 pin lines")
    for line in rows:
        m=re.fullmatch(r"          ([0-9a-f]{64})  ([A-Za-z0-9_./-]+)",line)
        need(m is not None,"prior actual pin syntax")
        h,p=m.groups();need(p not in pins and sha(blob(ACTUAL,p))==sha(blob(parent,p))==h,"actual prior input drift "+p);pins[p]=h
    for p,h in PINS.items():
        frozen=ACTUAL if p==TEMPLATE or p in FORMAL_SUPPORT else PACKAGES[p.rsplit("/",1)[0]][0]
        need((p not in pins or pins[p]==h) and sha(blob(parent,p))==sha(blob(frozen,p))==h,"exact new input "+p);pins[p]=h
    need(len(pins)==171,"exact transitive new input count")
    for d,(ref,_) in PACKAGES.items():
        need(git("ls-tree","-r",parent,"--",d)==git("ls-tree","-r",ref,"--",d),"exact package tree "+d)
    t=a+"\n"+"".join(f"          {h}  {p}\n" for p,h in sorted(pins.items()))+b
    a,body,b=splitblock(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY")
    lines=body.strip("\n").splitlines();need(len(lines)%3==0 and len(lines)>=3,"actual ancestor block")
    values={}
    for i in range(0,len(lines),3):
        m=re.fullmatch(r"          git cat-file -e ([0-9a-f]{40})\^\{commit\}",lines[i]);need(m is not None,"prior ancestor syntax")
        r=m[1];need(r not in values and lines[i+1]==f"          git merge-base --is-ancestor {r} HEAD","prior exact ancestry syntax")
        k=re.fullmatch(r'          test "\$\(git rev-list --count '+r+r'\.\.HEAD\)" = "([0-9]+)"',lines[i+2])
        need(k is not None and int(k[1])==int(git("rev-list","--count",r+".."+ACTUAL)),"actual prior count")
        values[r]=int(git("rev-list","--count",r+".."+parent));git("merge-base","--is-ancestor",r,parent)
    for r in dict.fromkeys((ACTUAL,*(x[0] for x in PACKAGES.values()))):
        values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=DEPTH,"bounded depth512 insufficient")
    t=a+"\n"+"".join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n+1}"\n' for r,n in values.items())+b
    # The actual old workflow path is itself a reviewed pin. Rewrite only
    # activation header/scope references, never the pin path in its block.
    a,body,b=splitblock(t,"          cat > ../inputs <<'END'","          END\n          printf")
    need(a.count(TEMPLATE)+b.count(TEMPLATE)==3,"exact prior activation path references")
    t=a.replace(TEMPLATE,NEW)+body+b.replace(TEMPLATE,NEW)
    t=once(t,ACTUAL_MESSAGE,MESSAGE)
    t=once(t,"name: Combined 36 cue-cleared paths and exact records compile","name: Combined 37 A05 A09 C E02 paths and strict records compile")
    t=once(t,"Verified account, five host outcomes and cue-cleared 36-path exact-record compile","Verified account, four dependency-closed new hosts and exact 37-path strict compile")
    t=once(t,f"github.event.before == '{ACTUAL_PARENT}'",f"github.event.before == '{parent}'")
    t=once(t,"          base="+ACTUAL_PARENT,"          base="+parent)
    t=once(t,f'          test "$(git show -s --format=%P HEAD)" = "{ACTUAL_PARENT}"',f'          test "$(git show -s --format=%P HEAD)" = "{parent}"')
    t=once(t,"--depth=256",f"--depth={DEPTH}")
    anchor="          shasum -a 256 -c ../inputs\n"
    prefix=(
      f'          test "$(git ls-tree HEAD -- {NEW} | cut -d\' \' -f1)" = 100644\n'
      f'          git diff --quiet 1cede001a6f0767e31b81f4980e47b206ff31c60 HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
      +''.join(f'          test "$(git rev-parse {ref}^{{tree}})" = "{tree}"\n' for ref,tree in dict(((ACTUAL,ACTUAL_TREE),*PACKAGES.values())).items())
      +''.join(f'          git ls-tree -r HEAD -- {d} | cmp - <(git ls-tree -r {ref} -- {d})\n' for d,(ref,_) in PACKAGES.items())
      +f'          test -z "$(find {" ".join(PACKAGES)} -type l -print)"\n')
    t=once(t,anchor,anchor+prefix)
    start=f'          python3 -I -B {OLD}/run.py check --ref "$GITHUB_SHA" > ../combined-source-check.log 2>&1 3>&-\n'
    end="          phase=ENCRYPTOR\n"
    a,body,b=splitblock(t,start,end)
    need("THIRD_F04_SOURCE_ONLY PASS" in body and "COMBINED35_D04_EXACT_EXTRACT_ONLY PASS" in body and "COMBINED36_PURGE_SOURCE_ONLY_OK" in body,"actual old source path")
    t=a[:-len(start)]+f'''          python3 -I -B {DIR}/test_run.py . -q > ../combined37-runner-regressions.log 2>&1 3>&-
          python3 -I -B {DIR}/run.py check --ref "$GITHUB_SHA" > ../combined37-source-check.log 2>&1 3>&-
          test "$(grep -xc '{CHECK}' ../combined37-source-check.log)" = 1
          printf 'COMBINED37_NEW_SOURCE_AND_RUNNER_REGRESSIONS OK\\n{CHECK}\\n' >&3
          phase=PREPARE
          python3 -I -B {DIR}/run.py prepare --ref "$GITHUB_SHA" 3>&-
          printf '{PREP}\\n' >&3
'''+b
    t=once(t,f'{OLD}/run.py compile --ref',f'{DIR}/run.py compile --ref')
    oldgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^COMBINED_HOST_FIXTURE (E02-annotation|A06-appearance|A07-progress|D04-removal-focus|A03-rtl-offset) (PASS|FAIL)$|^COMBINED_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    newgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS$|^COMBINED37_NEW_HOST (A05|A09|C-PARALLEL|E02) (PASS|FAIL)$|^COMBINED37_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    t=once(t,oldgrep,newgrep)
    t=once(t,"COMBINED36_PURGE_EXACT_FILELIST_COMPILE_ONLY OK",MARKER,2)
    anchor=f"          if ! grep -qx '{MARKER}' ../compile.log; then result=fail; fi"
    checks=""
    for marker in HOST_MARKERS:
        checks+=f"          if [[ \"$(grep -xc '{marker}' ../compile.log)\" != 1 ]]; then result=fail; fi\n"
    for name in HOSTS:
        checks+=f"          if [[ \"$(grep -xc 'COMBINED37_NEW_HOST {name} PASS' ../compile.log)\" != 1 ]]; then result=fail; fi\n"
    t=once(t,anchor,f'''          if [[ "$(grep -xc '{MARKER}' ../compile.log)" != 1 ]]; then result=fail; fi
{checks}          if [[ "$(grep -xc 'COMBINED37_STRICT_APP PASS' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -c '^COMBINED37_EXACT_INPUTS {{' ../compile.log)" != 1 ]]; then result=fail; fi''')
    t=once(t,"combined36-purge-filelist-diagnostics-","combined37-new4-strict-compile-diagnostics-")
    t=t.replace("module-compile-transfer","combined37-new4-transfer").replace("module-compile-failed","combined37-new4-failed")
    need(t.count(f"{DIR}/run.py compile --ref")==1 and "COMBINED_HOST_FIXTURE" not in t and "workflow_dispatch" not in t and "simctl" not in t and "test-without-building" not in t and "secrets." not in t,"four new hosts and compile-only")
    return t,pins,values
def verify(parent,head):
    t,_,_=render(parent)
    need(re.fullmatch(r"[0-9a-f]{40}",head) and git("show","-s","--format=%P",head).decode().strip()==parent,"exact direct parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact child path")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==t.encode(),"exact child mode/bytes")
def build(parent,out):
    t,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x") as f:f.write(t)
    print("COMBINED37_NEW4",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("COMBINED37_NEW4_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
