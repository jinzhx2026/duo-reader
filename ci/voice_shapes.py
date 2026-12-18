"""Audit native synthesis timings and samples. Requires ffmpeg and ffprobe."""
import argparse
import json
import math
from pathlib import Path
from voice_onset import RATE, inspect_start, read_clip

MODES = ("base","latent","text")
STAGES = ("input","duration","encoder","sampler","denoise","trim","vocoder","output")


def parse(lines, mode, *, languages=None, count=14, repeat=(1,11)):
    if languages is None:
        languages={12:"ja",13:"es"}
    records = [line.split() for line in lines if line.startswith(("SHAPE ","PROFILE ","NATIVE "))]
    records = [r for r in records if r[0:2] != ["NATIVE","macOS"]]
    if len(records) != count*3:
        raise ValueError(f"Expected {count} single-chunk measurements")
    rows = []
    for i in range(count):
        shape, profile, raw = records[3*i:3*i+3]
        if (shape[:2] != ["SHAPE",mode] or len(shape)!=6 or profile[0]!="PROFILE"
                or len(profile)!=9 or raw[:3]!=["NATIVE",str(i),languages.get(i,"en")]
                or raw[3:11:2]!=["COMPUTE","TIME","LENGTH","LEAD"] or not raw[11:]):
            raise ValueError(f"Bad trial {mode}-{i}")
        tokens, width, frames, padded = map(int,shape[2:])
        if (min(tokens,frames)<1 or width!=(max(48,tokens) if mode=="text" else tokens)
                or padded!=max({"latent":40,"min32":32}.get(mode,0),frames)):
            raise ValueError("Unexpected shape")
        times = dict(zip(STAGES,map(float,profile[1:])))
        compute, elapsed, duration, lead = map(float,raw[4:11:2])
        if (not all(math.isfinite(x) and x>=0 for x in [*times.values(),compute,elapsed,duration,lead])
                or not 0<sum(times.values())<=compute+.001 or not 0<compute<=elapsed
                or not lead<duration):
            raise ValueError("Invalid timing")
        rows.append(dict(text=" ".join(raw[11:]), tokens=tokens, width=width, frames=frames,
                         padded=padded, stages=times, compute=compute, duration=duration,
                         dominant=max(times,key=times.get)))
    if repeat and rows[repeat[0]]["text"]!=rows[repeat[1]]["text"]:
        raise ValueError("Missing repeat")
    return rows


def change(ref, test):
    result = dict(identical=ref==test, sample_count_delta=len(test)-len(ref))
    if len(test)==len(ref):
        error = sum((x-y)**2 for x,y in zip(ref,test))
        if error:
            result["signal_to_error_db"]=10*math.log10(sum(x*x for x in ref)/error)
    return result


def audit(folder):
    results = {}
    reference = []
    for mode in MODES:
        rows = parse((folder/f"{mode}.txt").read_text().splitlines(),mode)
        for i,row in enumerate(rows):
            clip = read_clip(folder/f"{mode}-{i}.wav")
            if len(clip)!=round(RATE*row["duration"]):
                raise ValueError("Sample count mismatch")
            row["lead"]=inspect_start(clip)["original_onset"]
            if mode=="base":
                reference.append(clip)
            elif any(row[k]!=results["base"][i][k] for k in ("text","tokens")):
                raise ValueError("Mismatched prompts")
            row.update(change(reference[i],clip))
            if i==1:
                first=clip
            if i==11:
                row["repeat"]=change(first,clip)
        results[mode]=rows
    return dict(trials=results, release_eligible=False,
                reason="Mac CPU probe only. Changed outputs require listening and device verification.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    print(json.dumps(audit(parser.parse_args().folder),indent=2,ensure_ascii=False))
