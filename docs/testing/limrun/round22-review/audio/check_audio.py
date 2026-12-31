#!/usr/bin/env python3
"""Diagnostic audio evidence only. Never identifies speech or certifies a provider recording."""
import argparse, array, hashlib, json, math, pathlib, subprocess, sys

RATE=16000
FRAME=320 # 20 ms
REQUIRED=("baseline", "play1", "pause", "play2", "natural_end", "settings_stop")
def run(*args):
    p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
    if p.stderr: raise ValueError(f"unexpected decoder diagnostics: {p.stderr[:400]!r}")
    return p.stdout

def digest(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        while b:=f.read(1024*1024): h.update(b)
    return h.hexdigest()

def probe(path, selection, extra):
    return json.loads(run("ffprobe","-v","error","-select_streams",selection,*extra,"-of","json",str(path)))

def frames(path, stream):
    return probe(path,stream,["-show_frames","-show_entries","frame=best_effort_timestamp_time,nb_samples"])["frames"]

def audit(path, receipt):
    # Expected SHA must come from independent provider receipt, not this checker.
    actual=digest(path)
    if actual!=receipt["sha256"]: raise ValueError("original SHA mismatch")
    v=probe(path,"v",["-show_streams"])["streams"]
    a=probe(path,"a",["-show_streams"])["streams"]
    if len(v)!=1 or len(a)!=1: raise ValueError("exactly one video and audio stream required")
    if v[0]["codec_name"]!="h264" or a[0]["codec_name"]!="aac": raise ValueError("unexpected native capture codec; inspect separately")
    vf,af=frames(path,"v"),frames(path,"a")
    if len(vf)<2 or len(af)<2: raise ValueError("empty timeline")
    vt=[float(x["best_effort_timestamp_time"]) for x in vf]
    at=[float(x["best_effort_timestamp_time"]) for x in af]
    vg=[y-x for x,y in zip(vt,vt[1:])]
    if min(vg)<=0 or max(vg)>0.75: raise ValueError("video timeline discontinuity")
    sr=int(a[0]["sample_rate"])
    ae=[x+int(f["nb_samples"])/sr for x,f in zip(at,af)]
    ag=[y-x for x,y in zip(ae,at[1:])]
    if any(y<=x for x,y in zip(at,at[1:])) or max(map(abs,ag))>0.05: raise ValueError("audio timeline discontinuity")
    if abs(at[0]-vt[0])>0.12 or abs(ae[-1]-vt[-1])>0.75: raise ValueError("A/V span mismatch")
    # Decode every frame of BOTH streams, not a selected excerpt.
    run("ffmpeg","-v","error","-xerror","-i",str(path),"-map","0:v:0","-map","0:a:0","-f","null","-")
    channels=int(a[0]["channels"])
    if not 1<=channels<=8: raise ValueError("unsupported channel count")
    pcm=array.array("f")
    pcm.frombytes(run("ffmpeg","-v","error","-xerror","-i",str(path),"-map","0:a:0","-c:a","pcm_f32le","-ar",str(RATE),"-f","f32le","-"))
    if sys.byteorder!="little": pcm.byteswap()
    if len(pcm)%channels or not all(math.isfinite(x) for x in pcm): raise ValueError("invalid PCM")
    duration=len(pcm)/channels/RATE
    if abs(duration-(ae[-1]-at[0]))>0.08: raise ValueError("decoded samples do not span timestamps")
    # Window times are independently optically aligned to video PTS, not app callback times.
    windows=receipt["windows"]
    if tuple(windows)!=REQUIRED: raise ValueError("missing/out-of-order phase names")
    metrics={}
    missing=[]
    oldend=0
    for label,bounds in windows.items():
        if bounds is None:
            missing.append(label)
            continue
        start,end=map(float,bounds)
        if not (math.isfinite(start) and math.isfinite(end) and oldend<=start<end and end-start>=1 and end<=vt[-1]-vt[0]): raise ValueError("invalid/overlapping phase window")
        oldend=end
        first=math.ceil((start+vt[0]-at[0])*RATE/FRAME)*FRAME
        stop=math.floor((end+vt[0]-at[0])*RATE/FRAME)*FRAME
        if not 0<=first<stop<=len(pcm)//channels: raise ValueError("phase outside captured audio")
        db=[]
        for off in range(first,stop,FRAME):
            # Strongest physical channel, no downmix cancellation.
            power=max(sum(pcm[(off+i)*channels+c]**2 for i in range(FRAME))/FRAME for c in range(channels))
            db.append(10*math.log10(max(power,1e-12)))
        metrics[label]={"frames":len(db),"p95_dbfs":sorted(db)[math.ceil(.95*len(db))-1],"max_dbfs":max(db),"db":db}
    if "baseline" not in metrics: raise ValueError("baseline phase not evidenced")
    floor=metrics["baseline"]["p95_dbfs"]
    # Quiet control windows must establish usable baseline. A high environmental floor is HOLD, not pass.
    threshold=max(-42.0, floor+15.0)
    holds=[]
    if floor>-52: holds.append("baseline contaminated or too noisy")
    for label,m in metrics.items():
        db=m.pop("db"); active=[x>=threshold for x in db]
        m["active_fraction"]=sum(active)/len(active)
        streak=0; longest=0
        for flag in active:
            streak=streak+1 if flag else 0; longest=max(streak,longest)
        m["longest_activity_s"]=longest*FRAME/RATE
        if label in ("play1","play2"):
            if m["active_fraction"]<.20 or longest<5: holds.append(label+" lacks sustained signal")
        elif m["active_fraction"]>.02 or longest>2:
            holds.append(label+" contains signal")
    return {"status":("HOLD" if holds else "PARTIAL_ACTIVITY_ONLY" if missing else "ACTIVITY_PATTERN_ONLY"), "holds":holds, "missing_phases":missing,
            "sha256":actual,"video_frames":len(vf),"audio_frames":len(af),"max_video_gap_s":max(vg),
            "audio_duration_s":duration,"threshold_dbfs":threshold,"metrics":metrics,
            "speech_identity":"NOT_VERIFIED","provider_authenticity":"NOT_VERIFIED",
            "semantic_anchor":"NOT_VERIFIED","ui_events":"NOT_VERIFIED"}

def main():
    p=argparse.ArgumentParser(); p.add_argument("video",type=pathlib.Path); p.add_argument("receipt",type=pathlib.Path); a=p.parse_args()
    try: result=audit(a.video,json.loads(a.receipt.read_text()))
    except (ValueError,KeyError,IndexError,TypeError,subprocess.CalledProcessError,OSError) as exc:
        result={"status":"HOLD","reason":str(exc),"speech_identity":"NOT_VERIFIED"}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["status"]=="ACTIVITY_PATTERN_ONLY" else 2
if __name__=="__main__": raise SystemExit(main())
