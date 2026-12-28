"""Dormant A06 two-TXT shared appearance / independent position evidence contract."""
import hashlib,json,math,plistlib,re,uuid
LIMIT=4<<20
def need(ok):
 if not ok:raise ValueError("A06 two-book isolation")
def sha(x):return hashlib.sha256(x).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:
  need(k not in d);d[k]=v
 return d
class UniqueDict(dict):
 def __setitem__(self,k,v):
  need(k not in self);super().__setitem__(k,v)
def fixture(letter):
 count,target=(48,14) if letter=="A" else (52,27)
 subject="北河蓝桥" if letter=="A" else "南山红塔"
 lines=tuple(f"{subject} {letter}-{i:02d}：这一段属于独立的合成校验原件。观察者沿着石路记录天色、树影和远山，每次返回都应看到同一段原文。" for i in range(count))
 raw=("\n".join(lines)+"\n").encode()
 return dict(title="Appearance"+letter,raw=raw,digest=sha(raw),lines=lines,target=target)
BOOKS={x:fixture(x) for x in ("A","B")}
OLD=(24,"暖白",0.0);CHANGED=(22,"薄荷",0.18);RESET=(20,"瓷白",0.0)
# Each stage is an independently observed host+UI barrier in a future exact
# fixture. Both files already imported prior to A-before.
STAGES=(
 ("A-before","A",OLD,False,False),
 ("A-after","A",CHANGED,False,False),
 ("B-before","B",CHANGED,True,False),
 ("B-reset","B",RESET,True,False),
 ("A-return","A",RESET,True,False),
 ("terminated",None,RESET,True,False),
 ("B-cold","B",RESET,True,True),
 ("A-cold","A",RESET,True,True),
)
def raw_plist(raw):
 need(type(raw) is bytes and 0<len(raw)<=LIMIT)
 return plistlib.loads(raw,dict_type=UniqueDict)
def verify_storage(prefs,archives,catalog,looked_b,appearance):
 expected={b["digest"]+".txt":b["raw"] for b in BOOKS.values()}
 need(type(archives) is dict and archives==expected)
 need(type(catalog) is bytes and 0<len(catalog)<=LIMIT)
 cat=json.loads(catalog,object_pairs_hook=unique)
 rows=cat["volumes"];need(type(rows) is list and len(rows)==2 and all(type(r) is dict for r in rows))
 for b in BOOKS.values():
  want={"id":b["digest"],"title":b["title"],"file":b["digest"]+".txt","source":None}
  need(sum(all(r.get(k)==v for k,v in want.items()) for r in rows)==1)
 p=raw_plist(prefs);need(isinstance(p,dict))
 point,paper,dim=appearance
 need(type(p.get("desk.points")) is int and p["desk.points"]==point and p.get("desk.stock")==paper)
 need(type(p.get("desk.dim")) in (int,float) and math.isfinite(p["desk.dim"]) and abs(p["desk.dim"]-dim)<=1e-6)
 # Test must set nondefault full-reader layout sentinels by ordinary UI first.
 need(p.get("desk.flowDefault") is True and type(p.get("desk.flowPoints")) is int and p["desk.flowPoints"]==26)
 expected_keys=set()
 for letter,b in BOOKS.items():
  key="owned."+b["digest"];position=key+".paragraph"
  if letter=="B" and not looked_b:
   need(key not in p and position not in p);continue
  expected_keys|={key,position}
  need(type(p.get(position)) is int and p[position]==b["target"])
  raw=p.get(key);need(type(raw) is bytes and 0<len(raw)<=LIMIT)
  r=json.loads(raw,object_pairs_hook=unique)
  need(type(r) is dict and type(r.get("page")) is int and r["page"]==b["target"])
  need(type(r.get("paragraphCount")) is int and r["paragraphCount"]==len(b["lines"]))
  # No annotations or bookmarks in this user-entry scenario. Normal dwell
  # may update extracts/visited, so do not require whole record byte identity.
  need(r.get("bookmarks")==[] and r.get("annotations") in (None,{}) and r.get("savedPassages") in (None,[]))
 # Only fresh, exactly 2 local TXT fixtures. Other historical books are valid
 # in ordinary installs, but not part of this isolated test.
 owned_plain={k for k in p if re.fullmatch(r"owned\.[0-9a-f]{64}(\.paragraph)?",k)}
 need(owned_plain==expected_keys)
def rect(value):
 need(type(value) is list and len(value)==4 and all(type(v) in (float,int) and math.isfinite(v) for v in value))
 x,y,w,h=value;need(w>0 and h>0)
 return x,y,w,h
def verify_ui(obs,letter,appearance):
 if letter is None:need(obs is None);return
 b=BOOKS[letter];i=b["target"]
 need(type(obs) is dict and set(obs)=={"digest","id","label","hittable","frame","viewport","appearance"})
 need(obs["digest"]==b["digest"] and obs["id"]=="owned-ink-"+str(i) and obs["label"]==b["lines"][i] and obs["hittable"] is True)
 x,y,w,h=rect(obs["frame"]);u,v,j,k=rect(obs["viewport"])
 need(u<=x and v<=y and x+w<=u+j and y+h<=v+k)
 point,paper,dim=appearance
 need(obs["appearance"]==f"{point} 磅 · {paper} · {round((1-dim)*100)}%")
def verify(seq):
 need(type(seq) is list and len(seq)==len(STAGES));install=None;old_pid=None;new_pid=None;previous=-1
 for row,(stage,book,appearance,looked_b,cold) in zip(seq,STAGES):
  need(type(row) is dict and set(row)=={"stage","epoch","device","installation","pids","prefs","archives","catalog","ui"})
  need(row["stage"]==stage and type(row["epoch"]) in (int,float) and math.isfinite(row["epoch"]) and row["epoch"]>previous)
  previous=row["epoch"]
  # Actual runner must prove identity/PIDs; these fields only enforce
  # equality/continuity in independently collected observations.
  ids=tuple(str(uuid.UUID(row[k])) for k in ("device","installation"))
  if install is None:install=ids
  need(ids==install)
  pids=row["pids"];need(type(pids) is list and all(type(p) is int and p>0 for p in pids))
  if book is None:need(pids==[])
  else:
   need(len(pids)==1)
   if cold:
    if new_pid is None:new_pid=pids[0];need(new_pid!=old_pid)
    need(pids==[new_pid])
   else:
    if old_pid is None:old_pid=pids[0]
    need(pids==[old_pid])
  verify_storage(row["prefs"],row["archives"],row["catalog"],looked_b,appearance)
  verify_ui(row["ui"],book,appearance)
 return True
