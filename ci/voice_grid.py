"""Check matching inputs, 138 WAVs and optional blind ASR. Never infer acoustic acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from statistics import median
from voice_shapes import parse, change
from voice_onset import inspect_start, read_clip, RATE

LANGS = {10:"ja",11:"es",12:"fr",13:"de",14:"ko",15:"pt",16:"it"}
SEEDS = ("42","917")
MODES = ("base","min32","latent")
DIGITS = "zero one two three four five six seven eight nine".split()


def read_rows(folder, mode, seed):
    lines = (folder/f"{mode}_{seed}.txt").read_text().splitlines()
    markers = [line.split() for line in lines if line.startswith("TRIAL ")]
    if len(markers)!=1 or len(markers[0])!=4 or markers[0][1:3]!=[mode,seed]:
        raise ValueError("Wrong trial conditions")
    fixture = markers[0][3]
    if not re.fullmatch(r"[0-9]{4}",fixture):
        raise ValueError("Invalid fixture number")
    rows = parse(lines,mode,languages=LANGS,count=23,repeat=None)
    for i,number in zip([17,19,21],["6127","1301",fixture]):
        original = rows[i]["text"]
        spoken = " ".join(DIGITS[int(c)] for c in number)
        if number not in original or original.replace(number,spoken)!=rows[i+1]["text"]:
            raise ValueError("Room speech changed text outside the number")
        for r in rows[i:i+2]:
            r["room"]=number
    return rows


def detected(line):
    """Conservative. Unparsed cardinal numbers and uncertain output need human review."""
    words = dict(zip(DIGITS,"0123456789"))
    words["oh"]="0"
    parts = re.findall(r"[0-9]+|[a-z]+",line.lower())
    return "".join(words.get(x,x if x.isdigit() else "") for x in parts)


def check_transcripts(folder, results):
    for model in ("small","medium.en"):
        data=json.loads((folder/f"review-{model}.json").read_text())
        keys={k for k,r in results.items() if model=="small" or "room" in r}
        if set(data)!=keys:
            raise ValueError("Missing or unexpected transcripts")
        for k in keys:
            results[k][model]=data[k]
            if "room" in results[k]:
                results[k][model+"_digits"]=detected(data[k])


def report(folder, transcripts=None):
    trials={}
    prompts=None
    stats={}
    for seed in SEEDS:
        originals=[]
        for mode in MODES:
            rows=read_rows(folder,mode,seed)
            ids=[r["text"] for r in rows]
            if prompts is None:
                prompts=ids
            if prompts!=ids:
                raise ValueError("Different input text")
            for i,r in enumerate(rows):
                name=f"{mode}_{seed}-{i}"
                clip=read_clip(folder/f"{name}.wav")
                if len(clip)!=round(RATE*r["duration"]):
                    raise ValueError("Duration mismatch")
                r.update(pcm_sha256=hashlib.sha256(clip.tobytes()).hexdigest(),
                         language=LANGS.get(i,"en"),seed=seed,mode=mode,
                         onset=inspect_start(clip)["original_onset"])
                if mode=="base":
                    originals.append(clip)
                elif r["frames"]!=trials[f"base_{seed}-{i}"]["frames"]:
                    raise ValueError("Unmatched frame lengths")
                r.update(change(originals[i],clip))
                trials[name]=r
    if transcripts is not None:
        check_transcripts(transcripts,trials)
    for mode in MODES:
        group=[r for r in trials.values() if r["mode"]==mode and r["frames"]<32]
        times=[r["compute"] for r in group]
        if not times:
            raise ValueError("No short inputs")
        stats[mode]=dict(n=len(times),median=median(times),maximum=max(times),
                         changed=sum(not r["identical"] for r in group))
    matches=sum(trials[f"min32_{s}-{i}"]["pcm_sha256"] == trials[f"latent_{s}-{i}"]["pcm_sha256"]
                for s in SEEDS for i in range(23))
    return dict(summary=stats, matching_width_pairs=matches, trials=trials,release_eligible=False,
                reason="Synthetic Mac CPU trials only. Need human review and device playback.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--transcripts",type=Path)
    args=p.parse_args()
    print(json.dumps(report(args.folder,args.transcripts),indent=2,ensure_ascii=False))
