"""Advance exact current C/D06 primary manifest by the one verified StarAtlas source result."""
import argparse,json
from pathlib import Path
import verify as v

CREF="0f1c43455403e46f0696b3e3cddf9dc10176b724"
CMANIFEST="ci/c-d06-selected-composition-draft/manifest.json"
CMHASH="4f112f64756c5d1a46d0af136c10c62e3113a6bde374f55d4fe5ab7b31f969d1"
CURRENT={"focusMap":"dd9a163bdc79a18de237b29308a03a89881501684ea48a691e953b2df98963fd",
         "fullMap":"699747f80a2fed8ad907266bb897d4dd66edf6168770fd147aaedcd766b7f961"}
POST={"focusMap":"72e42a6dd9ec91be7354a6fd3a57eb2405280ad3462eb0208c2583e276e87254",
      "fullMap":"e29dde37c86346cc4f14a21480d3d514a8306d63f1d8ac76aef5184990845116"}
CD={
 "DuoReader/ReadingLamp.swift":"d23ee8a9a0c5a6ae8581b80b2952432dcd0cd0d2b04e474c3798e0daf4bcf6e6",
 "DuoReader/SourcePolicy.swift":"cc0c16765d4cb26b264077590f8df2bc6615cbe1899c3704817061341ac620b2",
}
def project(old, prior_atlas, current):
    result={}
    for k,want in CURRENT.items():
        base=old[k]; predecessor=prior_atlas[k]; prior=current[k]
        v.need(v.mapsha(base)==v.OLD_MAP[k][1] and v.mapsha(predecessor)==v.NEW_MAP[k],
               "exact earlier selected40 manifests")
        v.need(v.mapsha(prior)==want and set(prior)==set(base) and prior[v.STAR]==v.PRE,
               "exact current C/D06 primary manifest")
        v.need({n:prior[n] for n in prior if prior[n]!=base[n]}==CD,
               "only C/D06 paths advanced")
        after={**prior,v.STAR:v.POST}
        v.need(after=={**predecessor,**CD} and v.mapsha(after)==POST[k],
               "both map-overlay orders exact")
        v.need({**after,v.STAR:v.PRE}==prior and
               {n for n in prior if prior[n]!=after[n]}=={v.STAR},
               "one-path scope, exact map reverse")
        result[k]=after
    v.need(all(result["fullMap"][p]==h for p,h in result["focusMap"].items()),
           "exact focus/full containment")
    return result
def inputs(repo,ref):
    _,source,_,prior_atlas=v.derive(repo,ref)
    v.need(v.sha(source.encode())==v.POST,"exact generated StarAtlas bytes")
    v.git(repo,"merge-base","--is-ancestor",CREF,ref)
    raw=v.git(repo,"show",ref+":"+CMANIFEST)
    v.need(raw==v.git(repo,"show",CREF+":"+CMANIFEST) and v.sha(raw)==CMHASH,
           "immutable current C/D06 manifest")
    old=json.loads(v.exact(repo,ref,v.MANIFEST))
    current=json.loads(raw)["primary"]
    return old,prior_atlas,current
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);a=p.parse_args()
    ref=v.git(a.repo,"rev-parse","HEAD").decode().strip()
    result=project(*inputs(a.repo,ref))
    print(json.dumps({"scope":"current C/D06 plus Atlas one-path map projection only",
        "starAtlas":v.POST,"map":{k:v.mapsha(m) for k,m in result.items()}},sort_keys=True))
