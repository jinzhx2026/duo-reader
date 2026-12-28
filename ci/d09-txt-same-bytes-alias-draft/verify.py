"""Exact independent two-donor synthetic source and helper validation only."""
import ast,hashlib,re,subprocess as sp,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REF='f549701c7f732165066da2941fc3d40ec8e8fa63'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok):
    if not ok:raise ValueError("exact TXT alias source")
def source(repo,path,digest):
    raw=sp.check_output(["git","--no-replace-objects","-C",str(repo),"show",REF+":"+path],timeout=60)
    need(sha(raw)==digest);return raw
def main(repo):
    old=source(repo,"ci/d09/FilesCancelTests.swift","89838afd9b2c2aa3f9b7bf560aa0a97ffd6ff98f65cf27e006960f0bb0beefba")
    swift=(HERE/"FilesSameBytesAliasTests.swift").read_bytes()
    need(sha(swift)=="7f630d5766d4182c12094b71b58aaef3bd4dbadab88b1aceb3b3ece18cc7efe1")
    a=b"    private func named(";b=b"    private func document("
    need(old.split(a,1)[1].split(b,1)[0]==swift.split(a,1)[1].split(b,1)[0])
    need(swift.count(b'launchEnvironment["D09_ALIAS_SESSION"] = session')==2 and b'ProcessInfo.processInfo.environment["D09_ALIAS_SESSION"]' in swift)
    donor=source(repo,"ci/d09/Donor/Courier.swift","e19ed3bee49633996e1e7336b91c725b6a6360ea4f271096a087dee42ff2d2d0")
    project=source(repo,"ci/d09/Donor/project.yml","eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157")
    marker=b'private let filename = "OrbitHarbor.txt"'
    orig_bundle=b"com.jin.orbitcourier"
    need(donor.count(marker)==1 and project.count(orig_bundle)==1)
    alias=donor.replace(marker,b'private let filename = "OrbitHarborAlias.txt"',1)
    p1=project.replace(orig_bundle,b"com.jin.duoalias.original",1);p2=project.replace(orig_bundle,b"com.jin.duoalias.alias",1)
    need(sha(alias)=="023569859b95ef59387524c84f2d92e7342bc4d2ee73401ccc1a3e4bd6cb86a5")
    need(sha(p1)=="cd7fde767a563aa0f824e36375e2bc09fdb546bd8d45f62973a0181e64788155" and sha(p2)=="9a87fd58902571e9d070efa4927a56d74d81e74ce1dded175af006d7d5e530fe")
    need(alias.replace(b'private let filename = "OrbitHarborAlias.txt"',marker,1)==donor)
    raw=(HERE/"test_alias.py").read_bytes()
    need(sha(raw)=="11bf2a06c4796888817adb8885608b8c52899a9406b00dcb4270e3c532f96ff0")
    literals=[x.value for x in ast.parse(raw).body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="PAYLOAD" for t in x.targets)]
    need(len(literals)==1 and isinstance(literals[0],ast.Call) and isinstance(literals[0].func,ast.Attribute) and literals[0].func.attr=="encode" and isinstance(literals[0].func.value,ast.Constant))
    payload=literals[0].func.value.value.encode()
    donor_payload=re.findall(rb'private let payload = Data\("([^"\n]+)"\.utf8\)',donor)
    need(len(donor_payload)==1 and len(payload)==80 and donor_payload[0].replace(b"\\n",b"\n")==payload)
    # Only temporary source files, no project generation, network, build or sign.
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for name,code,yml in (("original",donor,p1),("alias",alias,p2)):
            d=root/name;d.mkdir();(d/"Courier.swift").write_bytes(code);(d/"project.yml").write_bytes(yml)
            need((d/"Courier.swift").read_bytes()==code and (d/"project.yml").read_bytes()==yml)
    print("D09 TXT ALIAS EXACT TWO-DONOR SOURCE AND 80B PAYLOAD VERIFIED; NO SWIFT OR APP")
if __name__=="__main__":main(Path(sys.argv[1]).resolve(strict=True))
