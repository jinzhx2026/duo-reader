"""Exact dormant settings-only completed-page source gate, not Swift/native."""
import hashlib,itertools,re,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
REF="56b5fb9e2b0a3663746763a7c6aa748a58ddfc94"
STOCK="7fd40985ed3d7077ba3e5e516c9c8b04387c734344ec81cf644471e23bd7add0"
PATCH="91bb99ee27d845b6ed05361d01cc229e76dd4cd696058afa5a376c6072da6271"
POST="367c6bba4a10b1ffc85a00bb0a7cec640ac2d3bdbe683948528e55facecdae82"
INTENT="f8b661f2370b2c6e0f84b398cd9a0a9d5f4741031c80aee45029cc6b153211fc"
SETTINGS="40d65c4b16f638d66918c8cabcc26ad08195d2ab432cf8f7340187334ae742ab"
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*args):
    return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=30)
def get(repo,path,digest=None):
    raw=git(repo,"show",REF+":"+path)
    if digest is not None:need(sha(raw)==digest,"exact source "+path)
    return raw
def apply(source,patch,reverse=False):
    lines=source.splitlines(keepends=True)
    rows=patch.splitlines(keepends=True)
    need(rows[:2]==[b"--- a/ReadingLamp.swift\n",b"+++ b/ReadingLamp.swift\n"],"single patch path")
    i=2;delta=0;n=0
    while i<len(rows):
        m=re.fullmatch(rb"@@ -(\d+),(\d+) \+(\d+),(\d+) @@\n",rows[i]);need(m is not None,"exact hunk header")
        i+=1;a=[];b=[]
        while i<len(rows) and not rows[i].startswith(b"@@ "):
            r=rows[i];i+=1
            need(r[:1] in (b" ",b"-",b"+"),"hunk body")
            if r[:1] in (b" ",b"-"):a.append(r[1:])
            if r[:1] in (b" ",b"+"):b.append(r[1:])
        need(len(a)==int(m[2]) and len(b)==int(m[4]),"hunk size")
        if reverse:a,b=b,a
        k=int(m[3] if reverse else m[1])-1+delta
        need(k>=0 and lines[k:k+len(a)]==a,"exact hunk location/context")
        lines[k:k+len(a)]=b;delta+=len(b)-len(a);n+=1
    need(n==2,"exact two hunks")
    return b"".join(lines)
def render(repo):
    stock=get(repo,"DuoReader/ReadingLamp.swift",STOCK)
    patch=(HERE/"completed-settings.patch").read_bytes();need(sha(patch)==PATCH,"exact patch")
    post=apply(stock,patch);need(sha(post)==POST and apply(post,patch,True)==stock,"exact postimage/inverse")
    s=stock.decode();p=post.decode()
    old='    func stop() {\n        notice = ""\n'
    new=('    func stop(preserveCompletedPage: Bool = false) {\n'
         '        if !preserveCompletedPage || playing || active != nil || notice != "本页已读完" {\n'
         '            notice = ""\n        }\n')
    ob="            Button { voice.stop(); settings = true } label: {"
    nb="            Button { voice.stop(preserveCompletedPage: true); settings = true } label: {"
    need(s.count(old)==1 and s.count(ob)==1 and s.replace(old,new).replace(ob,nb)==p,"only exact two edits")
    need(p.count("preserveCompletedPage: true")==1,"one explicit opt-in")
    endpoint="    func move(to next: Int)"
    need(s.split(old,1)[1].split(endpoint,1)[0]==p.split(new,1)[1].split(endpoint,1)[0],"cleanup unchanged")
    need('if notice == "本页已读完" { index = 0; offset = 0; spokenRange = nil; clipProgress = nil }' in p,"ordinary replay reset unchanged")
    intent=get(repo,"ci/audio-session-intent-draft/listening-intent.patch",INTENT).decode()
    need("-"+ob+"\n+"+"            Button { stopForExit(); settings = true } label: {" in intent,
         "session-intent shares settings anchor; no automatic stacking")
    need("+    private func stopForExit() {" in intent and "+        voice.stop()" in intent,"session intent default stop")
    get(repo,"DuoReader/LampSettings.swift",SETTINGS)
    # Signature affects method-value references; audit the complete exact formal
    # Swift source tree, not just LampVoice callers found by textual type name.
    paths=git(repo,"ls-tree","-r","--name-only",REF).decode().splitlines()
    paths=[q for q in paths if q.endswith(".swift") and q.startswith(("DuoReader/","Config/","Share/","DuoReaderUITests/"))]
    need(len(paths)==90,"complete formal Swift path count")
    for q in paths:
        src=get(repo,q).decode()
        need(re.search(r"\.\s*stop\b(?!\s*\()",src) is None,"possible bare method reference "+q)
    return post
def truth_table():
    kept=[]
    for preserve,playing,active,complete in itertools.product((False,True),repeat=4):
        clears=not preserve or playing or active or not complete
        if not clears:kept.append((preserve,playing,active,complete))
        need(clears!= (preserve and not playing and not active and complete),"truth-table invariant")
    need(kept==[(True,False,False,True)],"only explicit completed idle state preserved")
if __name__=="__main__":
    render(Path(sys.argv[1]).resolve(strict=True))
    truth_table()
    print("EXACT PIN APPLY/REVERSE; 90 FORMAL SWIFT SOURCES; 16 SYNTHETIC CONDITIONS; NO SWIFT OR APP")
