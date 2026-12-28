"""Dormant exact Linux F03 position-domain host workflow; no activation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/f03-position-domain-linux-outer-draft';FILES=('README.md','generate.py','test_wiring.py')
NEW='.github/workflows/duo-f03-position-domain-linux-v1.yml'
MESSAGE='Test exact F03 integer position domain with Linux Swift [duo-f03-position-domain-linux-v1]'
OLD='.github/workflows/duo-e07-observed-readiness-linux-v1.yml';OLD_SHA='400de50e1417c88d2d36ed6bf2bcfc3f15307f155c855d025931fc3b73c2ee3d'
OLD_MESSAGE='Test exact E07 observed readiness with pure Swift Linux [duo-e07-observed-readiness-linux-v1]'
ACT='fb2853f07093c4e3b60ae055b18c6cc98fad3a3e';ACT_TREE='6ddf18b657cdfc80fbf8d440326c02b9be00efe6'
PREV='b94f67d1dd1492567ab0578d8101b008aa795b90';PREV_TREE='a8b4d11aa6eb24e77dd64ded9afea0b71447f619'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';BASE_TREE='bee549ee1df1ceaa7c6ca7d27088e8b2815ab907'
PRIOR='72f868968977bc55be64d1bd9c673a92572f928f';PRIOR_TREE='85cb74f41060fada64e6828f853d7e8dec7813ac'
SOURCE='884823e724411ba234260afd6239a97822f36786';SOURCE_TREE='5e0b257ebbf150dd719117544289867e0a13888c'
HOST='bcbacf815816ba1cbf5b8e1776d2118e19243794';HOST_TREE='9d001174cffa91e13d0d72a0567b8d85f7aa72c2'
HOSTDIR='ci/f03-position-domain-linux-draft';SOURCEDIR='ci/f03-position-domain-draft'
FREEZES={BASE:BASE_TREE,PRIOR:PRIOR_TREE,SOURCE:SOURCE_TREE,HOST:HOST_TREE,ACT:ACT_TREE,PREV:PREV_TREE}
PACKAGES=((SOURCEDIR,SOURCE,{'README.md':'4a099138b83a1f503f034d3266069c3303020be3413cd085684ea8d004e040ca','position-domain.patch':'94db9af651fde9fed9b0543d81259a1d2def05101c75ddc445f837889fc4d2fc','test_source.py':'b434e7271492d0e2e2c7b472e2ff40c646578c67cd947f6d84052160449a2c06'}),
(HOSTDIR,HOST,{'PositionDomainCheck.swift':'6230e13ffceddf1188693fa128eaaca6c5960b700b04d37272cdb29c54eaf585','README.md':'633b4becdba277e176da9fdbd2969f64852f396c375dcd3a76046844e51ff51b','module.modulemap':'6822c400e32b349385458fd701eeb88b1fd95a0e46a46439ac7aea9ea8efaa7f','prepare.py':'638a1c91c70c6290be8453667a112fa3f863d27738e5bdd5708bf799e3cec3ad','run_linux.sh':'7a5bd2e72926e063b0c1ccd7a550f21e5b82d9588be6d2aff4ea705839e5fa88','shim.h':'b052d8e561e942f97b503033ecd2eaa2b35213bdbf374983efe9e68eabdfc024','test_source.py':'4d4873710edbd513af5f4c1fdca1e14497993d15bc07591b4893b79b34dfe0b5'}))
PINS={'DuoReader/PassageIndex.swift':(BASE,'5db1ed90890aca47a31d685c53af933d2388a45a4fd6483c955602ac3ca3c653'),
'ci/f02-f03-minimal-integration-draft/minimal-integration.patch':(PRIOR,'cee0d895891a5b1d4920d89cd01fbc69595c36ffd08981bf0ae0a6aa62594f45'),OLD:(ACT,OLD_SHA)}
PRODUCT=('DuoReader','DuoReaderUITests','Config','Share','project.yml')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular source')
 return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact template anchor '+a[:80]);return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent  ,'exact parent identity')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',HOST+'..'+parent,'--',NEW),'unique workflow')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact actual E07 activation')
 # The known actual Linux ancestry is exact even if the checkout has
 # unrelated shallow boundaries older than the formal base.
 need(int(git(repo,'rev-list','--count',BASE+'..'+ACT))==690,'exact prior actual ancestry')
 git(repo,'merge-base','--is-ancestor',ACT,parent)
 distance=int(git(repo,'rev-list','--count',BASE+'..'+parent));suffix=int(git(repo,'rev-list','--count',ACT+'..'+parent))
 need(distance==690+suffix and int(git(repo,'rev-list','--count','--first-parent',BASE+'..'+parent))==distance,'exact complete linear relevant ancestry')
 counts={}
 for r,t in FREEZES.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact provenance tree');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<1024,'bounded1024 reserve')
 for p in PRODUCT:need(row(repo,parent,p)==row(repo,BASE,p),'formal source drift')
 pins={}
 def add(p,r,h):
  need((p not in pins or pins[p]==h) and sha(blob(repo,r,p))==sha(blob(repo,parent,p))==h,'exact input '+p);pins[p]=h
 for p,(r,h) in PINS.items():add(p,r,h)
 for folder,r,hs in PACKAGES:
  need(row(repo,parent,folder)==row(repo,r,folder) and set(git(repo,'ls-tree','-r','--name-only',r,'--',folder).decode().splitlines())=={folder+'/'+n for n in hs},'exact package')
  for n,h in hs.items():add(folder+'/'+n,r,h)
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for p in own:pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes() and len(pins)==16,'exact own source')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA,'exact actual template')
 prefix=raw.decode().split('          git merge-base --is-ancestor ',1)[0]
 prefix=once(prefix,'name: Exact E07 observed readiness pure Swift Linux','name: Exact F03 position domain pure Swift Linux')
 prefix=once(prefix,OLD,NEW,2);prefix=once(prefix,PREV,parent,2);prefix=once(prefix,OLD_MESSAGE,MESSAGE,2)
 prefix=once(prefix,'timeout-minutes: 5','timeout-minutes: 15')
 prefix=once(prefix,'Compile and run exact pure Swift assertions in isolated Linux scratch','Compile and run exact old/new index in isolated Linux scratch')
 prefix=once(prefix,'E07 OBSERVED READINESS LINUX','F03 POSITION DOMAIN LINUX')
 prefix=once(prefix,'e07-readiness.XXXXXXXX','f03-position-domain.XXXXXXXX')
 guards=''.join('          git merge-base --is-ancestor '+r+' HEAD\n          test "$(git rev-list --count '+r+'..HEAD)" = "'+str(n)+'"\n' for r,n in counts.items())
 guards+=''.join('          test "$(git rev-parse '+r+'^{tree})" = "'+t+'"\n' for r,t in FREEZES.items())
 guards+='          git diff --quiet "$formal" HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
 guards+='          test "$(git rev-parse HEAD:ci)" = "'+git(repo,'rev-parse',parent+':ci').decode().strip()+'"\n'
 pinblock="          cat > ../inputs <<'END'\n"+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+"          END\n          sha256sum -c ../inputs\n"
 tail="""          mkdir -m 700 "$tmp/regression" "$tmp/isolated-home" "$tmp/host"
          export TMPDIR="$tmp/regression" PYTHONDONTWRITEBYTECODE=1
          python3 -B ci/f03-position-domain-linux-draft/test_source.py "$PWD" "$GITHUB_SHA" -q 3>&-
          test -z "$(git status --short --untracked-files=all)"
          printf 'F03 POSITION DOMAIN LINUX INPUTS OK\\n' >&3
          phase=TOOLCHAIN
          test "$(uname -s):$(uname -m)" = Linux:x86_64
          source /etc/os-release
          test "$ID:$VERSION_ID" = ubuntu:24.04
          sw="$(command -v swiftc)"
          test -x "$sw"
          tool="$(timeout 20 "$sw" --version)"
          grep -Eq '^Swift version 6[.]4[.]3([[:space:]]|$)' <<< "$tool"
          grep -Fxq 'Target: x86_64-unknown-linux-gnu' <<< "$tool"
          printf 'F03 POSITION DOMAIN LINUX TOOLCHAIN OK\\n' >&3
          phase=SQLITE_DEPENDENCY
          pkg-config --exists sqlite3
          test -s /usr/include/sqlite3.h
          printf 'F03 POSITION DOMAIN LINUX SQLITE DEPENDENCY OK\\n' >&3
          phase=HOST_EXECUTION
          result="$(env -i HOME="$tmp/isolated-home" PATH="$PATH" TMPDIR="$tmp" LANG=C.UTF-8 bash ci/f03-position-domain-linux-draft/run_linux.sh "$PWD" "$GITHUB_SHA" "$tmp/host" 3>&-)"
          test "$result" = F03_LINUX_SWIFT_POSITION_DOMAIN_COMPLETE
          test -z "$(git status --short --untracked-files=all)"
          printf 'F03 POSITION DOMAIN LINUX SWIFT LEGACY AND CANDIDATE COMPLETE\\n' >&3
"""
 text=prefix+guards+pinblock+tail
 need(text.count('bash '+HOSTDIR+'/run_linux.sh')==1 and 'e07-observed-readiness-draft/test_source.py' not in text and 'upload-artifact' not in text and 'secrets.' not in text,'sole host scope')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'sole exact child')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F03 POSITION DOMAIN LINUX SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
