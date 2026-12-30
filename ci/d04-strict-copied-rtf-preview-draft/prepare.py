"""Read only exact public Swift sources, emit synthetic RTF fixture to new private output."""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
RECIPE=json.loads((HERE/"recipe.json").read_text())
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x):
    if not x:raise ValueError("PIN OR FIXTURE HOLD")
def bounded(path):
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= 200_000)
    return path.read_bytes()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("pinned_public_sources",type=Path);p.add_argument("fresh_out",type=Path)
    a=p.parse_args();src=a.pinned_public_sources.resolve(strict=True);out=a.fresh_out
    need(not a.pinned_public_sources.is_symlink() and not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(src))
    units={}
    for row in RECIPE["edits"]:
        name=Path(row["path"]).name
        raw=bounded(src/name);need(blob(raw)==row["input_sha"])
        before=row["before"].encode();prior=row["prior"].encode();after=row["after"].encode()
        need(raw.count(before)==1)
        old=raw.replace(before,prior,1);need(blob(old)==row["prior_sha"] and old.replace(prior,before,1)==raw)
        need(old.count(prior)==1)
        new=old.replace(prior,after,1)
        need(blob(new)==row["output_sha"] and new.replace(after,prior,1)==old)
        units[name]=new
    for row,path in [(RECIPE["parser"],src/Path(RECIPE["parser"]["path"]).name),(RECIPE["fixture"],HERE/RECIPE["fixture"]["name"])]:
        raw=bounded(path);need(blob(raw)==row["sha"]);units[path.name]=raw
    need(len(units)==4)
    h=br"{\rtf1\ansi\ansicpg1252\uc1 "
    samples={
        "plain.rtf":h+br"\u26631?\u-26472? \{A\} \\\par line\tab B\line {\b Visible} A\~B}"+b"\r\n",
        "second.rtf":h+br"Second book\par Different row}",
        "unsupported.rtf":h+br"Before {\field{\*\fldinst INCLUDETEXT sample.rtf}{\fldrslt untrusted result}} After}"+b"\r\n",
        "renamed.rtf":b"This is plain text, incorrectly renamed.",
        "encoding.rtf":h+b"bad high byte \x80}",
        "badversion.rtf":br"{\rtf10\ansi\ansicpg1252\uc1 wrong version}",
        "oversize.rtf":b"x"*((1<<20)+1),
        "other.rtfd":h+b"not an admitted extension}",
        "other.data":h+b"no generic admission}",
    }
    need(blob(samples["plain.rtf"])==RECIPE["priorDonor"]["plain"] and blob(samples["unsupported.rtf"])==RECIPE["priorDonor"]["unsupported"])
    hashes={k:sha(v) for k,v in samples.items()};need(len(set(hashes.values()))==len(samples)==9)
    allfiles={**units,**samples,"hashes.json":(json.dumps(hashes,sort_keys=True)+"\n").encode()}
    out.mkdir(mode=0o700)
    for name,raw in sorted(allfiles.items()):
        with (out/name).open("xb") as f:f.write(raw)
    (out/"sha256sums").write_text("".join(sha(raw)+"  "+name+"\n" for name,raw in sorted(allfiles.items())),encoding="ascii")
    print("D04 STRICT COPIED RTF INPUTS VERIFIED")
if __name__=="__main__":main()
