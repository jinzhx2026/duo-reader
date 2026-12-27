"""Distinct combined39 E06/B02/F05/A08 new3 strict compile native outer, dormant."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR="ci/combined39-e06-b02-f05-a08-compile-draft"
OLD="ci/combined36-purge-filelist-draft"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_PARENT="92a5cc2257dfb3f961ef26aa3b45509b243d1e57"
TEMPLATE=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
TEMPLATE_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
ACTUAL_MESSAGE="Compile combined 36 cue-cleared paths and exact SwiftFileList records [duo-combined36-d04-purge-exact-filelist]"
FREEZE="50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33";TREE="9a074e6d3187614e04182fbf417898f619e39bc9"
NEW=".github/workflows/duo-combined39-e06-b02-f05-a08-strict-compile.yml"
MESSAGE="Compile exact combined 39 E06 B02 F05 A08 paths and three new host fixtures [duo-combined39-e06-b02-f05-a08-strict-compile]"
MARKER="COMBINED39_E06_B02_F05_A08_NEW3_AND_STRICT_APP_OK"
CHECK="COMBINED39_E06_B02_F05_A08_SOURCE_REGRESSIONS_OK"
PREP="COMBINED39_E06_B02_F05_A08_SOURCE_ONLY_OK"
HOST_MARKERS=("E06_CHAPTER_SNAPSHOT_PROVENANCE_HOST_OK","B02_CANOPY_PLAYBACK_GATE_HOST_OK","F05_DIRECT_TOPIC_SOURCE_ROUTE_OK")
HOSTS=("E06","B02","F05")
DEPTH=512
PACKAGES={
 "ci/e06-chapter-snapshot-provenance-draft":("60809a1d722c8ac40fde4351e8fe1af5db111162","4567d0affdafec0701dbf2c38fd0c3587386112a"),
 "ci/e06-chapter-37-compile-draft":("75afccbcf3c34518a845a7911b86097cb147c7d1","3c51ef6a57be20feabbcba241f3c4dc1b1589d6c"),
 "ci/b02-canopy-terminal-draft":("e8dfde6bf21f73a98031a93ffd0305e3948d333e","2c81bd0dd16f766dd4d657b9d32929017b3bf1a9"),
 "ci/b02-canopy-37-compile-draft":("3ad69e3740e5b8a511213b250d434ad4452cbe85","54d830f19e7c8b46cd4fd9cd2c3bcecace4b534f"),
 "ci/f05-direct-topic-source-draft":("078d29d84bf12ff9511c70002a9b97445f40bdc9","5b63ef15bb3cc5f2c0db96dd075bf59ef0534551"),
 "ci/f05-direct-topic-37-compile-draft":("e8dfde6bf21f73a98031a93ffd0305e3948d333e","2c81bd0dd16f766dd4d657b9d32929017b3bf1a9"),
 "ci/a08-direct-entry-draft":("078d29d84bf12ff9511c70002a9b97445f40bdc9","5b63ef15bb3cc5f2c0db96dd075bf59ef0534551"),
 DIR:(FREEZE,TREE),
}
PINS={
 TEMPLATE:TEMPLATE_SHA,
 "ci/a08-direct-entry-draft/A08DirectEntryUITests.swift":"9e4538a83480c6b334466ff931c84a341aa265639428fb741775135b53766a63",
 "ci/a08-direct-entry-draft/README.md":"2b04b5fe3f01f21206b330f6dfd61265de6047b744a6145682d29a826af905ed",
 "ci/a08-direct-entry-draft/direct-note-entry.patch":"6540e9b017d5aed8d0ff698423548683477597e0b48af6a4574258276d84d205",
 "ci/a08-direct-entry-draft/prepare.py":"9872e0a69e1e70b670c4dccea83acf32c21abc67dafe3e2de995fefe613307ff",
 "ci/a08-direct-entry-draft/test_source.py":"a336fea86133b77bae1c7b5b183736a21ad70349f4e15a61a8370ba18de25dc7",
 "ci/b02-canopy-37-compile-draft/README.md":"701ae66b319285831a6202f5f9b567a1e073e602224e8c0ab013232d95bcc2ac",
 "ci/b02-canopy-37-compile-draft/run.py":"f499ae1d57b1bca2ab18693d4781c30481bcbd57655a0859c9a4f0370dfe6601",
 "ci/b02-canopy-37-compile-draft/test_run.py":"b2b683ed51d9122bb3021a708ca73c59653f042b19103349438cc909d2315079",
 "ci/b02-canopy-terminal-draft/CanopyPlaybackGateChecks.swift":"239a707af490078a75512ac0e5f913e641b525aff2266f990ab94dce75edec3f",
 "ci/b02-canopy-terminal-draft/README.md":"cf72d9fe4e226ae4a6cd1b691c143fa905e9ab211431259c3e31bcb578471b12",
 "ci/b02-canopy-terminal-draft/canopy-terminal.patch":"cd1e4bd8ff55b8a2785a8ba7e26b86907552484d14afb8b5c7809aa979d92c5d",
 "ci/b02-canopy-terminal-draft/extract_gate.py":"2bad3f2b31dc9b45f8955678e3d9d8edbd60bef7499653d04f1a63211ce48788",
 "ci/b02-canopy-terminal-draft/test_candidate.py":"f511b8c513bf88a066f367f7c92023bda18df7630721d949e51fbb6211df908c",
 "ci/combined39-e06-b02-f05-a08-compile-draft/README.md":"338893f34e2cf459b2aae83ed1bd892c4d41a95cc40d268321314b95cf7e0eed",
 "ci/combined39-e06-b02-f05-a08-compile-draft/run.py":"82943130b6f1fd8da91910c52c52d6f53389c9c72ab448ab15353aa055e76951",
 "ci/combined39-e06-b02-f05-a08-compile-draft/test_run.py":"523ae4cdf84e9cb5b8e0183e9b35f8347738fa24f0b1052ad215fd24b357bb97",
 "ci/e06-chapter-37-compile-draft/README.md":"2ceef079e9729acb0bd988ea4a7ecb9f2088de85d6940b142a832f17fffaa47a",
 "ci/e06-chapter-37-compile-draft/run.py":"baa3ff10ca47b8f828773287efc5c8559be0c5065e8f87fe7330fd387ba3024c",
 "ci/e06-chapter-37-compile-draft/test_run.py":"dcc1108297239b96cbb2798c09cd52c2f36163b9c49a03aa297ae1634748c36e",
 "ci/e06-chapter-snapshot-provenance-draft/ChapterSnapshotChecks.swift":"8367642f54900a73fa62e122916d7cebd54b77b5105c435235c49c4f202891f3",
 "ci/e06-chapter-snapshot-provenance-draft/ChapterSnapshotProvenance.swift":"8726f42a9b9b771f98666673e3a1638a0979a214f9efb880967deb5ad9220983",
 "ci/e06-chapter-snapshot-provenance-draft/README.md":"cb7e38c80884b2a7631512d768b51fc82efb9230076530b7d47a1074eb4d0b4c",
 "ci/e06-chapter-snapshot-provenance-draft/chapter-snapshot.patch":"2d9fb7920f0474c911cf5b655b05f3ce8afc4ff4cb7d1210bec2be1dcdcee00d",
 "ci/e06-chapter-snapshot-provenance-draft/extract_host.py":"b62e594981c59bac254946b606ed421a0a6720bd238abd06e272a17b28c0e3e5",
 "ci/e06-chapter-snapshot-provenance-draft/test_candidate.py":"fe897599a40f1afc02afdcd34ce27711fd924f6fd6ee70465716052bd1de927b",
 "ci/f05-direct-topic-37-compile-draft/README.md":"ad6f39e37fba5b1ca0006ca29ac564d92970e06e9a69bb60509e8ba00a8f4f21",
 "ci/f05-direct-topic-37-compile-draft/run.py":"685941f7994769f142b897c9dd364c5668b01e0dbd84e63d0985d31001c082e8",
 "ci/f05-direct-topic-37-compile-draft/test_run.py":"e7153848bd1425a9df6160e30068c1dc93c31859cfe1bc305ccd47114fc09b67",
 "ci/f05-direct-topic-source-draft/AtlasTopicSourceRoute.swift":"e112b90e40396883738dd8a840056617ee68ead42f8d3ef8f79473b40bd6cca2",
 "ci/f05-direct-topic-source-draft/README.md":"ffd246ae7a218783e0e754e98db2435be0f7c1281fc7f884f35853ac4a78cd0f",
 "ci/f05-direct-topic-source-draft/TopicSourceRouteTests.swift":"489c3bc80034396525ba16bf5c4ab9d7e4a3303aa7fd2a9ac13c51bc0425f4e0",
 "ci/f05-direct-topic-source-draft/prepare.py":"43762b0d7ff3fc78b16c986cfdd53b640369f9d795639ffc30f8afcff1115114",
 "ci/f05-direct-topic-source-draft/test_candidate.py":"bc365618abb79adca1a9d3f5e8d84e803d086d3e975b7da1c923518ab590cd21",
 "ci/f05-direct-topic-source-draft/topic-source.patch":"06871978866bfd5febf61b69d2b33ccb52814d33e19f50ef088e3672566ab8ba",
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
    need(not git("ls-tree",parent,"--",NEW),"new combined39 workflow already exists")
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
        frozen=ACTUAL if p==TEMPLATE else PACKAGES[p.rsplit("/",1)[0]][0]
        need((p not in pins or pins[p]==h) and sha(blob(parent,p))==sha(blob(frozen,p))==h,"exact new input "+p);pins[p]=h
    need(len(pins)==161,"exact transitive new input count")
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
    t=once(t,"name: Combined 36 cue-cleared paths and exact records compile","name: Combined 39 E06 B02 F05 A08 paths and strict records compile")
    t=once(t,"Verified account, five host outcomes and cue-cleared 36-path exact-record compile","Verified account, three new hosts and exact 39-path strict compile")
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
    t=a[:-len(start)]+f'''          python3 -I -B {DIR}/test_run.py . -q > ../combined39-runner-regressions.log 2>&1 3>&-
          python3 -I -B {DIR}/run.py check --ref "$GITHUB_SHA" > ../combined39-source-check.log 2>&1 3>&-
          test "$(grep -xc '{CHECK}' ../combined39-source-check.log)" = 1
          printf 'COMBINED39_NEW_SOURCE_AND_RUNNER_REGRESSIONS OK\\n{CHECK}\\n' >&3
          phase=PREPARE
          python3 -I -B {DIR}/run.py prepare --ref "$GITHUB_SHA" 3>&-
          printf '{PREP}\\n' >&3
'''+b
    t=once(t,f'{OLD}/run.py compile --ref',f'{DIR}/run.py compile --ref')
    oldgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^COMBINED_HOST_FIXTURE (E02-annotation|A06-appearance|A07-progress|D04-removal-focus|A03-rtl-offset) (PASS|FAIL)$|^COMBINED_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    newgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS$|^COMBINED39_NEW_HOST (E06|B02|F05) (PASS|FAIL)$|^COMBINED39_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    t=once(t,oldgrep,newgrep)
    t=once(t,"COMBINED36_PURGE_EXACT_FILELIST_COMPILE_ONLY OK",MARKER,2)
    anchor=f"          if ! grep -qx '{MARKER}' ../compile.log; then result=fail; fi"
    t=once(t,anchor,f'''          if [[ "$(grep -xc '{MARKER}' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -xc '{HOST_MARKERS[0]}' ../compile.log)" != 1 || "$(grep -xc '{HOST_MARKERS[1]}' ../compile.log)" != 1 || "$(grep -xc '{HOST_MARKERS[2]}' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -xc 'COMBINED39_NEW_HOST E06 PASS' ../compile.log)" != 1 || "$(grep -xc 'COMBINED39_NEW_HOST B02 PASS' ../compile.log)" != 1 || "$(grep -xc 'COMBINED39_NEW_HOST F05 PASS' ../compile.log)" != 1 || "$(grep -xc 'COMBINED39_STRICT_APP PASS' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -c '^COMBINED39_EXACT_INPUTS {{' ../compile.log)" != 1 ]]; then result=fail; fi''')
    t=once(t,"combined36-purge-filelist-diagnostics-","combined39-new3-strict-compile-diagnostics-")
    t=t.replace("module-compile-transfer","combined39-new3-transfer").replace("module-compile-failed","combined39-new3-failed")
    need(t.count(f"{DIR}/run.py compile --ref")==1 and "COMBINED_HOST_FIXTURE" not in t and "workflow_dispatch" not in t and "simctl" not in t and "test-without-building" not in t and "secrets." not in t,"three new hosts and compile-only")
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
    print("COMBINED39_NEW3",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("COMBINED39_NEW3_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
