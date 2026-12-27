"""Independent A02 actual midpoint/seen-only suppression and no-repeat marker replay."""
import hashlib,json,math,plistlib,re,uuid
STAGES=("initial","midpoint","stopped","cold","final")
EVENTS={"mount","task-start","skip-initial","skip-delayed","hint-mounted","hint-disappeared","first-completed","unmount"}
LOG_LIMIT=64<<10;PREF_LIMIT=4<<20
LEGACY="reader.marginHint.v1"; SEEN="reader.marginHintSeen.v1"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def unique(rows):
    d={}
    for k,v in rows:need(k not in d,"duplicate JSON field");d[k]=v
    return d
def parse(raw):return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite")))
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def num(x):need(type(x) in (int,float) and math.isfinite(x),"finite actual time");return float(x)
def uid(x):
    need(type(x) is str and re.fullmatch("[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}",x),"native UUID")
    return str(uuid.UUID(x))
class UniquePlist(dict):
    def __setitem__(self,k,v):
        need(k not in self,"duplicate raw plist field");super().__setitem__(k,v)
def prefs(raw):
    if raw is None:return False,False
    need(type(raw) is bytes and 0<len(raw)<=PREF_LIMIT,"actual bounded plist")
    obj=plistlib.loads(raw,dict_type=UniquePlist)
    need(type(obj) in (dict,UniquePlist),"raw app preference dictionary")
    for k in (LEGACY,SEEN):need(k not in obj or type(obj[k]) is bool,"actual Boolean preference value")
    return obj.get(LEGACY,False),obj.get(SEEN,False)
def events(raw):
    if raw is None:return []
    need(type(raw) is bytes and 0<len(raw)<=LOG_LIMIT and raw.endswith(b"\n"),"complete actual passive JSONL")
    rows=[parse(l) for l in raw.decode("utf8","strict").splitlines()]
    for e in rows:
        need(type(e) is dict and set(e)=={"event","margin","value","pid","introduced","seen","hint","defaultsIntroduced","defaultsSeen","epoch"} and e["event"] in EVENTS and e["margin"]=="controls","actual midpoint observer schema")
        need(type(e["value"]) is str and len(e["value"])<=512 and {"mode=book","anchor=1","pages=1"}<=set(e["value"].split()),"exact actual fixed first-page anchor")
        need(type(e["pid"]) is int and e["pid"]>0 and all(type(e[k]) is bool for k in ("introduced","seen","hint","defaultsIntroduced","defaultsSeen")),"actual state/PID types")
        need(e["introduced"]==e["defaultsIntroduced"] and e["seen"]==e["defaultsSeen"],"actual AppStorage/default state mismatch")
        num(e["epoch"])
    need(all(a["epoch"]<=b["epoch"] for a,b in zip(rows,rows[1:])),"actual event chronology")
    return rows
def one(rows,event):
    group=[e for e in rows if e["event"]==event];need(len(group)==1,"missing/duplicate actual "+event);return group[0]
def initial_or_midpoint(stage,rawlog,rawprefs,pid):
    ev=events(rawlog);flags=prefs(rawprefs)
    if stage=="initial":
        need(not ev and rawlog is None and flags==(False,False),"fresh initial no hint/preferences")
        return None
    need(stage=="midpoint" and sorted(e["event"] for e in ev)==["hint-mounted","mount","task-start"],"exact actual mounted first hint before completion")
    m,t,h=[one(ev,n) for n in ("mount","task-start","hint-mounted")]
    need(m["epoch"]<=h["epoch"] and .30<=h["epoch"]-t["epoch"]<=2.,"actual delayed hint mount")
    need(all(not e["introduced"] and not e["seen"] and not e["hint"] and e["pid"]==pid for e in (m,t)),"fresh actual first mount/task")
    need(h["pid"]==pid and not h["introduced"] and h["seen"] and h["hint"] and flags==(False,True),"actual mounted hint and independent persisted seen without legacy dismissal")
    return h
def row_check(row,stage,phone,rawlog,rawprefs):
    need(type(row) is dict and set(row)=={"stage","udid","container","signalEpoch","readStart","readEnd","pids","eventsBytes","eventsSHA256","prefsBytes","prefsSHA256"} and row["stage"]==stage and row["udid"]==uid(phone) and row["container"]==uid(row["container"]),"exact actual stage/device/container")
    a,b,c=map(num,(row["signalEpoch"],row["readStart"],row["readEnd"]))
    need(a<=b<=c<=a+(85 if stage=="midpoint" else 40),"bounded actual observation window")
    need(type(row["pids"]) is list and len(row["pids"])==(0 if stage=="stopped" else 1) and all(type(v) is int and v>0 for v in row["pids"]),"actual process inventory")
    for label,raw,limit in (("events",rawlog,LOG_LIMIT),("prefs",rawprefs,PREF_LIMIT)):
        need(raw is None or type(raw) is bytes and 0<len(raw)<=limit,"bounded raw observation")
        need(type(row[label+"Bytes"]) is int and row[label+"Bytes"]==(len(raw) if raw else 0) and row[label+"SHA256"]==(sha(raw) if raw else None),"actual raw bytes/hash")
    expected={"initial":(False,False),"midpoint":(False,True),"stopped":(False,True),"cold":(False,True),"final":(True,True)}
    need(prefs(rawprefs)==expected[stage],"actual persisted keys stage mismatch")
    need((rawlog is None)==(stage=="initial"),"exact event log presence")
def ack_check(ack,row,h,rawlog,rawprefs):
    need(type(ack) is dict and set(ack)=={"version","requestEpoch","mountedEpoch","observationEpoch","ackEpoch","pid","introduced","seen","logSHA256","prefsSHA256"} and ack["version"]=="A02-MIDPOINT-ACK-1","actual ACK schema")
    need(num(ack["requestEpoch"])==row["signalEpoch"] and num(ack["mountedEpoch"])==h["epoch"] and num(ack["observationEpoch"])==row["readEnd"] and type(ack["pid"]) is int and ack["pid"]==row["pids"][0],"actual ACK observation identity")
    t=num(ack["ackEpoch"]);need(ack["requestEpoch"]<=ack["mountedEpoch"]<=ack["observationEpoch"]<=t<=ack["mountedEpoch"]+1.8,"actual ACK before automatic hide")
    need(ack["introduced"] is False and ack["seen"] is True and ack["logSHA256"]==sha(rawlog) and ack["prefsSHA256"]==sha(rawprefs),"actual ACK raw proof")
def marks(log):
    if isinstance(log,bytes):log=log.decode("utf8","strict")
    need(type(log) is str and len(log.encode())<=16<<20,"bounded actual XCT log")
    order=[];times={};stable={};ack=None
    for line in log.splitlines():
        if line.startswith("A02MID_ARM "):
            p=line.split();need(len(p)==4,"actual arm");key="arm:"+p[1]+":"+p[2];t=num(float(p[3]))
        elif line.startswith("A02MID_UI "):
            p=line.split();need(len(p)==3,"actual stage");key=p[1];t=num(float(p[2]))
        elif line.startswith("A02MID_ACK "):
            need(ack is None,"one actual midpoint ACK");ack=parse(line[len("A02MID_ACK "):]);key="ack";t=num(ack["ackEpoch"])
        elif line.startswith("A02MID_TERMINATE "):
            p=line.split();need(len(p)==2,"one actual terminate command");key="terminate";t=num(float(p[1]))
        elif line.startswith("A02MID_STABLE "):
            p=line.split();need(len(p)==5,"actual stable interval")
            key="stable:"+p[1];a,b,elapsed=map(lambda x:num(float(x)),p[2:])
            need(4.7<=elapsed<=80 and a<b and abs((b-a)-elapsed)<=.35,"full actual stable interval")
            stable[p[1]]=(a,b,elapsed);t=b
        else:continue
        need(key not in times,"duplicate UI marker")
        times[key]=t;order.append(key)
    wanted=["arm:01-first-midpoint:start","first-begin","arm:01-first-midpoint:midpoint","ack","terminate","stopped","arm:01-first-midpoint:end","arm:02-cold-suppression:start","relaunched","cold-begin","stable:cold-window-end","cold-window-end","arm:02-cold-suppression:cold-suppressed","long-press-begin","long-press-open","focus-hide","stable:final-window-end","final-window-end","arm:02-cold-suppression:end"]
    need(order==wanted and all(times[a]<times[b] for a,b in zip(order,order[1:])),"exact actual UI and process/clip chronology")
    need(ack is not None and 0<=times["terminate"]-num(ack["mountedEpoch"])<=2.55,"actual termination request before interval")
    for n,before in (("cold-window-end","cold-begin"),("final-window-end","focus-hide")):
        need(times[before]<stable[n][0] and stable[n][1]<=times[n],"actual full stable window bounds")
    return times,stable,ack
def verify(rows,snapshots,phone,log):
    need(type(rows) is list and len(rows)==5 and type(snapshots) is dict and tuple(snapshots)==STAGES,"five ordered raw observations")
    for stage,row in zip(STAGES,rows):
        snap=snapshots[stage];need(type(snap) is dict and set(snap)=={"events","prefs"},"exact observed raw fields")
        row_check(row,stage,phone,snap["events"],snap["prefs"])
    need(len({r["container"] for r in rows})==1 and all(a["readEnd"]<b["signalEpoch"] for a,b in zip(rows,rows[1:])),"same container and host observation chronology")
    first_pid=rows[0]["pids"][0];cold_pid=rows[3]["pids"][0]
    need(rows[1]["pids"]==[first_pid] and rows[2]["pids"]==[] and rows[4]["pids"]==[cold_pid] and cold_pid!=first_pid,"independent actual process stop and changed cold PID")
    times,stable,ack=marks(log)
    signals=["arm:01-first-midpoint:start","arm:01-first-midpoint:midpoint","arm:01-first-midpoint:end","arm:02-cold-suppression:cold-suppressed","arm:02-cold-suppression:end"]
    need([r["signalEpoch"] for r in rows]==[times[n] for n in signals],"actual host/marker request binding")
    raw=[snapshots[s]["events"] for s in STAGES]
    need(raw[0] is None and all(raw[i].startswith(raw[i-1]) for i in range(2,5)) and len(raw[3])>len(raw[2]) and len(raw[4])>len(raw[3]),"same append-only actual passive log")
    mounted=initial_or_midpoint("midpoint",raw[1],snapshots["midpoint"]["prefs"],first_pid)
    ack_check(ack,rows[1],mounted,raw[1],snapshots["midpoint"]["prefs"])
    first=events(raw[1]);stopped=events(raw[2]);cold=events(raw[3]);final=events(raw[4])
    need(all(times["arm:01-first-midpoint:midpoint"]<=e["epoch"]<=times["ack"] for e in first),"first actual mount after user request")
    need(not any(e["event"]=="first-completed" for e in final),"first automatic completion must not occur")
    need(sum(e["event"]=="hint-mounted" for e in final)==1,"no repeated hint anywhere")
    for e in stopped[len(first):]:
        need(e["event"]=="hint-disappeared" and e["pid"]==first_pid and e["seen"] and not e["introduced"] and times["terminate"]<=e["epoch"]<=times["stopped"],"no legacy completion/teardown mutation")
    def skip_window(group,introduced,start,end):
        need(sorted(e["event"] for e in group)==["mount","skip-initial","task-start"],"explicit mounted skipped task required")
        t,k=one(group,"task-start"),one(group,"skip-initial")
        need(t["epoch"]<=k["epoch"] and all(e["pid"]==cold_pid and e["introduced"] is introduced and e["seen"] and not e["hint"] and start<=e["epoch"]<=end for e in group),"exact actual explicit suppression")
    skip_window(cold[len(stopped):],False,times["cold-begin"],times["cold-window-end"])
    remaining=final[len(cold):]
    unmount=one(remaining,"unmount")
    need(unmount["pid"]==cold_pid and unmount["introduced"] and unmount["seen"] and not unmount["hint"] and times["long-press-begin"]<=unmount["epoch"]<=times["final-window-end"],"actual gesture unmount/focus")
    skip_window([e for e in remaining if e["event"]!="unmount"],True,times["long-press-open"],times["final-window-end"])
    need(all(e["epoch"]>=unmount["epoch"] for e in remaining if e["event"]!="unmount"),"actual normal focus remount")
    return dict(scope="actual-midpoint-ordinary-phone-only",firstPID=first_pid,coldPID=cold_pid,seenBeforeTerminate=True,
                legacyDismissalBeforeColdGesture=False,firstCompleted=False,coldSeenSuppression=True,normalLongPressAndFocus=True,
                mountedEpoch=mounted["epoch"],terminateEpoch=times["terminate"],coldStableSeconds=stable["cold-window-end"][2],
                actualOpticalAcceptance="pending",guaranteedHardKillFlush=False,physicalDevice=False)
