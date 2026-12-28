"""Only for official Button(action: close) followed by onDisappear."""
def require(ok):
    if not ok:
        raise ValueError("official exit contract")

def cancel_pair(events):
    kinds = [e["stage"] for e in events]
    def ids(stage):
        return [e["generation"] for e in events if e["stage"] == stage]
    submitted = ids("submitted")
    require(len(submitted) == 2 and len(set(submitted)) == 2)
    first, second = submitted
    for stage in ["request", "didStart", "range"]:
        require(ids(stage) == submitted)
    require(ids("stopAccepted") == [first] and ids("reset") == [first])
    require(first in ids("didCancel") and first not in ids("finished"))
    require(kinds.count("retryTap") == 1 and kinds.index("reset") < kinds.index("retryTap"))
    require([e["generation"] for e in events[kinds.index("retryTap"):] if e["stage"] == "request"] == [second])
    require(kinds.count("close") == 1 and not ids("stopRejected") and not ids("timeout"))
    # Official close action dismisses first. onDisappear must then stop the active request.
    require(first > 0 and second > 0 and not ids("finished"))
    require(ids("cancel") == [first, second])
    close = kinds.index("close")
    end = events[close]
    tail = events[close+1:]
    require(len(tail) in (1,2))
    stop = tail[0]
    require(stop["stage"] == "cancel" and stop["generation"] == second)
    require(0 <= stop["ns"] - end["ns"] <= 1_000_000_000)
    if len(tail) == 2:
        late = tail[1]
        require(late["ns"] >= stop["ns"])
        require(late["stage"] == "didCancel" and late["generation"] == second)
        require(0 < late["ns"] - end["ns"] <= 1_000_000_000)
    require([e["generation"] for e in events[:close] if e["stage"] == "didCancel"] == [first])
    for gen in submitted:
        speaker = next(e["speaker"] for e in events if e["generation"] == gen and e["stage"] == "request")
        require(speaker > 0 and all(e["speaker"] == speaker for e in events if e["generation"] == gen))
    require(all(e["generation"] in (0, first, second) for e in events
                if e["stage"] in {"cancel","didCancel","reset","range","didStart","request","submitted"}))
    require(ids("selected") == submitted)
    picks = [e["quality"] for e in events if e["stage"] in ("selected", "submitted")]
    require(len(set(picks)) == 1)
    order = ["tap", "entry", "request", "selected", "submitted", "didStart", "range",
             "didCancel", "reset", "cancel", "retryTap", "request", "selected", "submitted",
             "didStart", "range", "close"]
    require([k for k in kinds[:close+1] if k in order] == order)
    require(kinds.index("range") < kinds.index("stopAccepted") < kinds.index("retryTap"))
    require(not any(e["generation"] == first and e["stage"] in ("finished","range","didStart","submitted")
                    for e in events[kinds.index("reset")+1:]))


if __name__ == "__main__":
    # Unedited marks from 52339476808, in logged order (ns converted from ms).
    rows = [[6929000,1,0,"created","-"],[28336000,1,0,"warm","-"],[28345000,1,0,"prepare","-"],[29812000,1,0,"ready","-"],[420092000,1,0,"catalog","-"],[9678606000,0,0,"tap","-"],[9762924000,5,0,"created","-"],[10237359000,5,0,"entry","-"],[10240213000,5,0,"prepare","-"],[10240510000,5,0,"ready","-"],[10280325000,5,0,"catalog","-"],[10616796000,5,9,"request","-"],[10616870000,5,9,"read","-"],[10619128000,5,9,"detector","-"],[10640459000,5,9,"automatic","-"],[10640462000,5,9,"mandarin","-"],[10640584000,5,9,"ranked","-"],[10640589000,5,9,"selected","standard"],[10642466000,5,9,"submitted","standard"],[12357872000,5,9,"didStart","-"],[13750613000,5,9,"range","-"],[13750633000,5,9,"stopAccepted","-"],[14175250000,5,9,"didCancel","-"],[14175858000,5,9,"reset","-"],[14176299000,5,9,"cancel","-"],[21414137000,0,0,"retryTap","-"],[21424374000,5,11,"request","-"],[21424476000,5,11,"read","-"],[21424855000,5,11,"detector","-"],[21464904000,5,11,"automatic","-"],[21464907000,5,11,"mandarin","-"],[21465753000,5,11,"ranked","-"],[21467586000,5,11,"selected","standard"],[21470252000,5,11,"submitted","standard"],[21651517000,5,11,"didStart","-"],[21889380000,5,11,"range","-"],[31911765000,0,0,"close","-"],[31935925000,5,11,"cancel","-"]]
    e = [dict(ns=n,speaker=s,generation=g,stage=k,quality=q) for n,s,g,k,q in rows]
    cancel_pair(e)
    late = dict(e[-1], stage="didCancel", ns=e[-1]["ns"]+50000000)
    cancel_pair(e+[late])
    def red(events):
        try: cancel_pair(events)
        except ValueError: return
        raise AssertionError("invalid sequence accepted")
    red(e[:-1])
    red(e[:-2]+e[-2:][::-1])
    red(e[:-1]+[dict(e[-1], generation=9)])
    red(e[:-1]+[dict(e[-1], ns=e[-2]["ns"]+1000000001)])
    red(e+[late,late])
    for change in [dict(stage=x) for x in ("finished","submitted","reset","retryTap","range","cancel")] + [
            dict(speaker=6), dict(generation=9), dict(ns=e[-2]["ns"]+1000000001)]:
        red(e+[dict(late,**change)])
    for stage in ("retryTap","didCancel","close","reset","stopAccepted"):
        red([x for x in e if x["stage"]!=stage])
    print("OFFICIAL_EXIT replay PASS and invalid sequences rejected")
