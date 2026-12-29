"""Generate an inert matrix review from the pinned public sources; never run it."""
import hashlib
import json
from pathlib import Path

ROOT_RECIPE = "ci/share-matrix-root-readiness-draft/recipe.json"
MATRIX_PATH = "ci/share-format-matrix/matrix.py"
BASE = "b0d388160952fb7709cb4bf60300d8ce75cc0b27"

def blob(source):
    if isinstance(source,str):
        source=source.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(source)).encode()+b"\0"+source).hexdigest()

def require(ok,why):
    if not ok:
        raise ValueError(why)

def apply(source,edits,reverse=False):
    for a,b in reversed(edits) if reverse else edits:
        if reverse:
            a,b=b,a
        require(a and source.count(a)==1,"unique matrix edit")
        source=source.replace(a,b,1)
    return source

# Existing native route validation stays in place. The new proof is additional
# and applies only when the exact new non-TXT source has been generated.
EDITS=[
('''def marks(route,fmt):
    return smoke.MARKS[route][:-2]+SPECS[fmt].read_marks
''','''def marks(route,fmt):
    old=smoke.MARKS[route][:-2]+SPECS[fmt].read_marks
    if fmt=="txt": return old
    need(old.count("export")==1 and old.count("save")==1 and "save-root" not in old,
         "save-root mark template drift")
    at=old.index("export")+1
    need(at<=old.index("save"),"save-root route order")
    return old[:at]+("save-root",)+old[at:]

def verify_save_root_marker(logs,fmt):
    if fmt=="txt": return
    # Only actual stage lines produced by mark(), never a substring in a
    # hierarchy dump, a similarly named diagnostic, or an extra argument.
    rows=re.findall(r"(?m)^[ \\t]*D09 (export|save-root|save) ([0-9]+(?:\\.[0-9]+)?)[ \\t]*\\r?$",logs)
    need([stage for stage,_ in rows]==["export","save-root","save"],
         "unique ordered non-TXT export root evidence")

def apply_root_readiness(source,fmt):
    recipe=CI/"share-matrix-root-readiness-draft/recipe.json"
    need(recipe.is_file() and not recipe.is_symlink(),"root readiness recipe identity")
    raw=recipe.read_bytes()
    need(hashlib.sha256(raw).hexdigest()=="d203438651256a127fad506e7b8b1b4d61278837c976724033e7463cc6610420",
         "root readiness recipe drift")
    f=json.loads(raw)["formats"][fmt]
    def git_blob(value):
        data=value.encode("utf-8","strict")
        return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\\0"+data).hexdigest()
    need(git_blob(source)==f["input_sha"],"pre-readiness Swift source drift")
    for edit in f["edits"]:
        source=replace(source,edit["before"],edit["after"],edit.get("count",1))
    need(git_blob(source)==f["output_sha"],"post-readiness Swift source drift")
    return source
'''),
('''        output+=body+tail
    return output
''','''        output+=body+tail
    return apply_root_readiness(output,fmt)
'''),
('''    logs=d09.evidence_file(OUT/"run.log",8<<20).decode(errors="replace")
    cursor=0
''','''    logs=d09.evidence_file(OUT/"run.log",8<<20).decode(errors="replace")
    verify_save_root_marker(logs,fmt)
    cursor=0
''')
]

def render(root):
    recipe=(root/ROOT_RECIPE).read_bytes()
    require(blob(recipe)=="c97be90f1376ea2c52c1a7bcff0ca2b3d44cbfcc","readiness recipe pin")
    manifest=json.loads(recipe)
    for path,pin in manifest["pins"].items():
        require(blob((root/path).read_bytes())==pin,"public source pin "+path)
    prior=(root/MATRIX_PATH).read_bytes().decode("utf-8","strict")
    require(blob(prior)=="643394600123f165fea207edffd337340985b742","matrix pin")
    out=apply(prior,EDITS)
    require(apply(out,EDITS,True)==prior,"inverse matrix")
    return out
