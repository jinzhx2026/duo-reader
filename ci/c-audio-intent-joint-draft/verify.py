import hashlib,json,pathlib,re,sys
here=pathlib.Path(__file__).parent
r=json.loads((here/"recipe.json").read_bytes())
root=pathlib.Path(sys.argv[1])
def need(c,m):
    if not c: raise ValueError(m)
def blob(s):
    b=s.encode("utf-8")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
raw={}
for p,h in r["pins"].items():
    s=(root/p).read_bytes().decode("utf-8")
    need(blob(s)==h,p)
    raw[p]=s
def hunks(p):
    out=[]
    for h in re.split(r"^@@ [^\n]+\n",p,flags=re.M)[1:]:
        lines=[l for l in h.split("\n") if l and l[0] in " +-"]
        out.append({"before":"".join(l[1:]+"\n" for l in lines if l[0]!="+"),"after":"".join(l[1:]+"\n" for l in lines if l[0]!="-")})
    return out
def app(s,es,rev=False):
    for e in reversed(es) if rev else es:
        a,b=e["before"],e["after"]
        if rev:a,b=b,a
        need(bool(a) and s.count(a)==1,"anchor "+a[:80])
        s=s.replace(a,b,1)
    return s
def unique(s,a,b):
    need(s.count(a)==1,"rebind "+a)
    return s.replace(a,b,1)
ip=raw["ci/audio-session-intent-draft/listening-intent.patch"]
def section(path):
    marker="diff --git a/"+path+" b/"+path+"\n"
    need(ip.count(marker)==1,marker)
    return hunks(ip.split(marker)[1].split("diff --git")[0])
stock=raw["DuoReader/ReadingLamp.swift"]
tt=hunks(raw["ci/audio-terminal-exact-inert/ReadingLamp.swift.patch"])
cc=hunks(raw["ci/c-completed-settings-draft/completed-settings.patch"])
ii=section("DuoReader/ReadingLamp.swift")
joint=app(app(stock,tt),cc)
need(blob(joint)==r["expectedJoint"],"owner scoped candidate")
need(app(app(joint,cc,True),tt,True)==stock,"joint reverse")
rb=r["rebind"]; i=rb["intentIndex"]
# The only known collision is the settings action in the old intent hunk.
need([j for j,e in enumerate(ii) if joint.count(e["before"])!=1]==[i],"only exact conflict")
ri=[dict(e) for e in ii]
ri[i]["before"]=unique(ri[i]["before"],rb["old"],rb["completed"])
ri[i]["after"]=unique(ri[i]["after"],rb["intent"],rb["combined"])
final=app(app(joint,ri),[r["extension"]])
need(blob(final)==r["expectedLamp"],"combined hash")
need(app(app(final,[r["extension"]],True),ri,True)==joint,"strict inverse")
# Independently compose intent then terminal then rebind completed hunk.
rc=[dict(e) for e in cc]
rc[1]["before"]=unique(unique(rc[1]["before"],rb["old"],rb["intent"]),rb["closeOld"],rb["closeNew"])
rc[1]["after"]=unique(unique(rc[1]["after"],rb["completed"],rb["combined"]),rb["closeOld"],rb["closeNew"])
other=app(app(stock,ii),tt)
alt=app(app(other,rc),[r["extension"]])
need(alt==final,"orders")
need(app(app(alt,[r["extension"]],True),rc,True)==other,"alternate inverse")
need(app(app(other,tt,True),ii,True)==stock,"stock inverse")
for p,x in r["other"].items():
    if p=="DuoReader/LampSettings.swift":
        h=hunks(raw["ci/c-preview-lifecycle-draft/preview-route-loss.patch"])
    else:h=section(p)
    need(len(h)==x["hunks"],p+" hunk count")
    if p=="DuoReader/ListeningIntent.swift":
        need(not (root/p).exists() and len(h)==1 and not h[0]["before"],"absent helper")
        out=h[0]["after"]
    else:
        out=app(raw[p],h);need(app(out,h,True)==raw[p],p+" inverse")
    need(blob(out)==x["post"],p+" post")
def controls(s):return all(s.count(x)==1 for x in r["controls"])
need(controls(final),"source controls")
for term in r["controls"]:
    need(not controls(final.replace(term,"",1)),"mutation "+term)
need("      - path: DuoReader\n" in raw["project.yml"],"helper target")
print(f'{len(raw)} exact Git pins; owner joint exact; 2 combined orders and inverses; {len(r["other"])} sibling outputs; {len(r["controls"])} source controls + {len(r["controls"])} deletion controls; target source path check.')
print("Source only, no Swift, audio, native, activation or actual device claim.")
