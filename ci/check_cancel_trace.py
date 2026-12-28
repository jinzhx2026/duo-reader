"""Offline metadata controls only. No simulator or audio claim."""
from pathlib import Path
from voice_stages import cancel_pair, patch, report
from copy import deepcopy

# Only monotonic marks from Duo 52257950005 job 161604515658.
red = [{"ns":12471000,"speaker":1,"generation":0,"stage":"created","quality":-1,"edge":"mark","span":0},{"ns":38890000,"speaker":1,"generation":0,"stage":"warm","quality":-1,"edge":"mark","span":0},{"ns":38899000,"speaker":1,"generation":0,"stage":"prepare","quality":-1,"edge":"mark","span":0},{"ns":40278000,"speaker":1,"generation":0,"stage":"ready","quality":-1,"edge":"mark","span":0},{"ns":469194000,"speaker":1,"generation":0,"stage":"catalog","quality":-1,"edge":"mark","span":0},{"ns":9224961000,"speaker":0,"generation":0,"stage":"tap","quality":-1,"edge":"mark","span":0},{"ns":9372520000,"speaker":5,"generation":0,"stage":"created","quality":-1,"edge":"mark","span":0},{"ns":10138855000,"speaker":5,"generation":0,"stage":"entry","quality":-1,"edge":"mark","span":0},{"ns":10142828000,"speaker":5,"generation":0,"stage":"prepare","quality":-1,"edge":"mark","span":0},{"ns":10142928000,"speaker":5,"generation":0,"stage":"ready","quality":-1,"edge":"mark","span":0},{"ns":10210822000,"speaker":5,"generation":0,"stage":"catalog","quality":-1,"edge":"mark","span":0},{"ns":10848525000,"speaker":5,"generation":9,"stage":"request","quality":-1,"edge":"mark","span":0},{"ns":10848622000,"speaker":5,"generation":9,"stage":"read","quality":-1,"edge":"mark","span":0},{"ns":10851244000,"speaker":5,"generation":9,"stage":"detector","quality":-1,"edge":"mark","span":0},{"ns":10875012000,"speaker":5,"generation":9,"stage":"automatic","quality":-1,"edge":"mark","span":0},{"ns":10875019000,"speaker":5,"generation":9,"stage":"mandarin","quality":-1,"edge":"mark","span":0},{"ns":10875219000,"speaker":5,"generation":9,"stage":"ranked","quality":-1,"edge":"mark","span":0},{"ns":10875225000,"speaker":5,"generation":9,"stage":"selected","quality":0,"edge":"mark","span":0},{"ns":10881065000,"speaker":5,"generation":9,"stage":"submitted","quality":0,"edge":"mark","span":0},{"ns":13236545000,"speaker":5,"generation":9,"stage":"didStart","quality":-1,"edge":"mark","span":0},{"ns":15925621000,"speaker":5,"generation":9,"stage":"range","quality":-1,"edge":"mark","span":0},{"ns":15925683000,"speaker":5,"generation":9,"stage":"stopAccepted","quality":-1,"edge":"mark","span":0},{"ns":16167367000,"speaker":5,"generation":9,"stage":"didCancel","quality":-1,"edge":"mark","span":0},{"ns":16167594000,"speaker":5,"generation":9,"stage":"finished","quality":-1,"edge":"mark","span":0},{"ns":29491060000,"speaker":0,"generation":0,"stage":"close","quality":-1,"edge":"mark","span":0}]
report(red)
def reject(name, events):
    try:
        cancel_pair(events)
    except ValueError:
        print("rejected", name)
        return
    raise AssertionError(name)

reject("observed-cancel-then-finish", red)
real = red[:next(i for i,e in enumerate(red) if e["stage"] == "finished")]
green = deepcopy(real)
for stage in "reset cancel retryTap request selected submitted didStart range cancel close".split():
    g = 9 if stage == "reset" or (stage == "cancel" and green[-1]["stage"] == "reset") else 0 if stage in ("retryTap","close") else 11
    green.append(dict(ns=green[-1]["ns"]+1000000, stage=stage, speaker=5 if g else 0,
                      generation=g, quality=0 if stage in ("selected","submitted") else -1, edge="mark", span=0))
report(green)
cancel_pair(green)
print("accepted synthetic manual retry")
for name,stage in [("auto","retryTap"),("missing-reset","reset"),("missing-close","close")]:
    reject(name,[e for e in green if e["stage"] != stage])
for stage in ["submitted","didCancel","range"]:
    reject("duplicate-"+stage,green+[next(e for e in green if e["stage"]==stage)])
for field,new in [("quality",1),("generation",9)]:
    bad=deepcopy(green)
    bad[-5][field]=new
    reject("wrong-"+field,bad)
bad=deepcopy(green)
bad[-3],bad[-4]=bad[-4],bad[-3]
reject("range-before-start",bad)
src=patch(Path("DuoReader/ReadingLamp.swift").read_text())
assert src.count("let accepted = synthesizer.stopSpeaking") == 1
assert src.count("LampSpeechTerminal.take(") == 1
print("candidate instrumentation seam OK")

late = dict(green[-2], stage="didCancel", ns=green[-1]["ns"]+60_000_000)
cancel_pair(green+[late])
for key,value in [("speaker",6),("generation",9),("generation",12),("stage","finished"),
                  ("stage","reset"),("stage","submitted"),("ns",green[-1]["ns"]+1_000_000_001)]:
    reject("late-"+key+str(value),green+[dict(late, **{key:value})])
reject("double late",green+[late,late])
reject("before close",green[:-1]+[dict(late,ns=green[-2]["ns"]),green[-1]])
reject("without cancellation",green[:-2]+[green[-1],late])
reject("without close",green[:-1]+[late])
reject("old finished before close",green[:-1]+[dict(late,stage="finished",generation=9),green[-1]])
