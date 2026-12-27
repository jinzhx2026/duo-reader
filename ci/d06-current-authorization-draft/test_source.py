"""Exact D06 one-path current OS authorization projection (source-only)."""
import argparse,difflib,hashlib,json,re,subprocess as sp,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
PATH='DuoReader/SourcePolicy.swift'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
ACT30='f3452710e0748055f2738935a79a9ad3752800af';TREE30='68da04561ecc5eb958a5194c42bd2025fa4569e6'
ACT36='78e94919ff2500b96f36e271248faf99b0763621';TREE36='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
RECIPE='f1a3c634fd5dc1916ee4752101e70877455eb17a';RECIPE_TREE='dd2592ec4d4fc1fff1e6c806ae14bb1088786100'
FORMAL_SHA='35461b1e43edec67c4a142beb3b5ca9dd3b040f58ba6e32ea8ca7cc9094dcd3f'
OLD='e981c99667f4945fb9ddca412e7e9672f5bae62579072ee56ec86f4fa640a3ae'
NEW='f7d0598062cb8e100f6cf493355d91496e4b8308bc835162abe41a39fbfc522d'
PATCH_SHA='819d79e860f93ea61e10bf7c5ede3dc59c37d6e2539b89d40a1cdb41a7b0c631'
MAP36='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW36='99c0846d6b88acbfb9c1e5d94196157d1a04bdcf7a3281912cea81cc10f61112'
MAP42='3304e1f18cef9161511df6362efb50b56ddfdf0320ee99ab963505a006c86583';NEW42='1fb2f30ab412231f0290b4d0b441b092402a97d63f41337669ae78f23296f0cb'
PINS=(
 ('ci/source-policy-route-draft/route.patch','c7d011c5004313e70a3b562a9c664d3d5076316b3e54059ae0ad1096f94dce20','cc81fe1e9f6dce4cb98c1c459d8978f8ae31b1a25d0b9ed02eff87546c1e9c1d'),
 ('ci/store-download-draft/download-lifecycle.patch','8409b5c6a4831f49cda03fd773cb794082747f4731f72a31547de87000a33c5b','6e7e10c11e4f32899ec2fe84499bc66aa0ed92dd232299cd34b9ec80d2ab16d1'),
 ('ci/d07-url-followup/admission-key.patch','677b267d9a279bf3b6cc7f8bc09e8fbdbab922566fc179e8bdaab6c4a47340ee','698ebe5473d766944066d0341beddca434552353da2c76d1d6d102ad76de3c5a'),
 ('ci/d07-capability-followup/filesystem-key.patch','1a298e27cd3a7905c8841a2665ad26775e71a5cbc40b950fee3b06372c1b4599','c1f1f8463ee545b8435d58394fc1d5d6bba4d92ca4527f5b8535f340da7637d4'),
 ('ci/d07-directory-entry-followup/directory-entry.patch','40b7fe26506d06f77197411880974faae5857fe909dc8a308bc8d92820fb748d','e981c99667f4945fb9ddca412e7e9672f5bae62579072ee56ec86f4fa640a3ae'))
MANIFEST='ci/consolidated-42-integration-draft/manifest.json';MANIFEST_SHA='b7b423c3c30486bc68a96bc35efd6d3538af48a593e9cfe2d17a4b830fdf4ca6'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,freeze,path,h):
 raw=(repo/path).read_bytes()
 need((repo/path).resolve()==repo/path and (repo/path).stat().st_nlink==1 and raw==git(repo,'show',ref+':'+path)==git(repo,'show',freeze+':'+path) and sha(raw)==h,'exact tracked pin '+path)
 return raw
def apply(raw,patch,reverse=False):
 marker='diff --git a/'+PATH+' b/'+PATH+'\n';text=patch.decode();need(text.count(marker)==1,'exact single source path')
 chunk=text.split(marker,1)[1].split('\ndiff --git ',1)[0]
 src=raw.decode().splitlines(keepends=True)
 hunks=list(re.finditer(r'(?m)^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@[^\n]*\n',chunk));need(hunks,'source patch hunks')
 for i,h in enumerate(hunks):
  body=chunk[h.end():hunks[i+1].start() if i+1<len(hunks) else len(chunk)].splitlines(keepends=True)
  before=[x[1:] for x in body if x.startswith((' ','-'))];after=[x[1:] for x in body if x.startswith((' ','+'))]
  if reverse:before,after=after,before
  hits=[j for j in range(len(src)-len(before)+1) if src[j:j+len(before)]==before]
  need(len(hits)==1,'exact unambiguous patch preimage')
  at=hits[0];src[at:at+len(before)]=after
 return ''.join(src).encode()
def reconstruct(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out source')
 for r,t in ((ACT30,TREE30),(ACT36,TREE36),(RECIPE,RECIPE_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact provenance tree');git(repo,'merge-base','--is-ancestor',r,ref)
 raw=exact(repo,ref,BASE,PATH,FORMAL_SHA)
 for p,h,after in PINS:
  raw=apply(raw,exact(repo,ref,ACT30,p,h));need(sha(raw)==after,'exact ordered source stage')
 need(sha(raw)==OLD,'exact final30/actual36 source bytes')
 m=json.loads(exact(repo,ref,RECIPE,MANIFEST,MANIFEST_SHA));full=m['finalMap'];prior=full.copy()
 for n in m['newAuditedPaths']:prior.pop(n)
 for n,h in m['recipeBaseSHA256'].items():
  if n in prior:prior[n]=h
 need(len(prior)==36 and len(full)==42 and mapsha(prior)==MAP36 and mapsha(full)==MAP42 and prior[PATH]==full[PATH]==OLD,'exact prior map with independent overlaps')
 need(mapsha({**prior,PATH:NEW})==NEW36 and mapsha({**full,PATH:NEW})==NEW42,'exact single-path map successor')
 return raw
def fixture(repo,ref,patch):
 old=reconstruct(repo,ref);need(sha(patch)==PATCH_SHA and patch.count(b'diff --git ')==1,'exact independent patch')
 new=apply(old,patch);need(sha(new)==NEW and apply(new,patch,True)==old,'exact postimage and reverse')
 return old,new
def extract(new):
 text=new.decode()
 start=text.index('enum CatalogScope: String')
 end=text.index('// Queue identity denotes one actual directory entry.',start)
 permits=text.index('// A download admission belongs to the observed source session',end)
 actor=text.index('@MainActor\nfinal class RegionLocator',permits)
 return ('import Foundation\n'+text[start:end]+text[permits:actor]).encode()
def projection(shop,fix,system,online):
 # Synthetic finite truth table only, not Swift/CoreLocation.
 if not online:return 'local'
 if fix=='CN' or shop=='CHN' or (fix is None and system=='CN'):return 'mainland'
 if fix is None:return 'local'
 return 'us' if fix=='US' and shop=='USA' else 'general'
class Tests(unittest.TestCase):
 def test_exact_source_and_overlap(self):
  old,new=fixture(REPO,REF,(HERE/'authorization-projection.patch').read_bytes())
  a,b=old.decode(),new.decode()
  self.assertIn('return SourcePolicy.scope(shop: shop, fix: country, system: system, online: online == true)',a)
  self.assertIn('return SourcePolicy.scope(shop: locator.shop, fix: locator.country, system: fallbackRegion,',a)
  self.assertIn('return SourcePolicy.scope(shop: shop, fix: authorizedSourceCountry, system: system, online: online == true)',b)
  self.assertIn('return SourcePolicy.scope(shop: locator.shop, fix: locator.authorizedSourceCountry, system: fallbackRegion,',b)
  self.assertEqual(b.count('authorizedSourceCountry'),3)
  self.assertEqual(a[a.index('    private func applyPath('):a.index('struct SourceLibrary:')],b[b.index('    private func applyPath('):b.index('struct SourceLibrary:')])
  self.assertEqual(a[a.index('    private var country: String? { locator.country'):a.index('    private var scope: CatalogScope {')],b[b.index('    private var country: String? { locator.country'):b.index('    private var scope: CatalogScope {')])
  self.assertIn('if testingChanges || ProcessInfo.processInfo.arguments.contains("-regionProof") { return country }',b)
  self.assertIn('return SourcePolicy.currentAuthorizedFix(country, authorized: authorized)',b)
  self.assertIn('authorized ? fix : nil',b)
  self.assertNotIn('-d06PermissionAudit',b)
  self.assertIn('struct SourceDownloadPermit: Equatable',extract(new).decode())
 def test_deterministic_predelegate_counterexample(self):
  old=projection('USA','US','US',True);new=projection('USA',None,'US',True)
  self.assertEqual((old,new),('us','local'))
  for shop in (None,'USA','CHN','JPN'):
   for fix in (None,'US','CN','JP'):
    for system in (None,'US','CN','JP'):
     for online in (False,True):
      self.assertIn(projection(shop,None,system,online),('local','mainland'))
      self.assertEqual(projection(shop,fix if True else None,system,online),projection(shop,fix,system,online))
 def test_wrong_patch_refused(self):
  old=reconstruct(REPO,REF);patch=(HERE/'authorization-projection.patch').read_bytes()
  with self.assertRaises(ValueError):fixture(REPO,REF,patch+b'\n')
  with self.assertRaises(ValueError):apply(old.replace(b'fix: country, system: system',b'fix: stale, system: system'),patch)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('--extract',type=Path);p.add_argument('-q',action='store_true');options=p.parse_args();REPO=options.repo.resolve();REF=git(REPO,'rev-parse','HEAD').decode().strip()
 if options.extract:
  _,new=fixture(REPO,REF,(HERE/'authorization-projection.patch').read_bytes())
  out=options.extract.resolve();need(not out.exists() and not out.is_relative_to(REPO) and not REPO.is_relative_to(out),'fresh disjoint extraction');out.mkdir(mode=0o700)
  raw=extract(new);(out/'RegionRules.swift').write_bytes(raw);print('D06 AUTHORIZATION SOURCE EXTRACT',sha(raw))
 else:unittest.main(argv=[sys.argv[0]]+(['-q'] if options.q else []))
