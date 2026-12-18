"""Check matching inputs, 138 or 294 WAVs and optional blind ASR. Never infer acoustic acceptance."""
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
    count = sum(line.startswith("SHAPE ") for line in lines)
    if count not in (23, 49):
        raise ValueError("Unexpected grid size")
    rows = parse(lines,mode,languages=LANGS,count=count,repeat=None)
    rooms = {17:"6127", 19:"1301", 21:fixture}
    if count == 49:
        n = int(fixture)
        rooms.update({43:f"{n%1000:04d}", 45:f"{(n+3571)%10000:04d}", 47:f"{(n+7283)%10000:04d}"})
    for i,number in rooms.items():
        original = rows[i]["text"]
        spoken = " ".join(DIGITS[int(c)] for c in number)
        if original.count(number) != 1 or original.replace(number,spoken)!=rows[i+1]["text"]:
            raise ValueError("Room speech changed text outside the number")
        rows[i].update(room=number, reading="direct")
        rows[i+1].update(room=number, reading="digits")
    return rows


def detected(line):
    """Conservative. Unparsed cardinal numbers and uncertain output need human review."""
    words = dict(zip(DIGITS,"0123456789"))
    words["oh"]="0"
    match = re.search(r"\broom\s+(?:number\s+)?(?:(?:was|is)\s+)?(.+)", line.lower())
    if not match:
        return ""
    phrase = re.sub(r"\s+upstairs[.!?]*$", "", match[1]).strip(" .!?")
    parts = re.split(r"[\s-]+", phrase)
    if not all(x in words or re.fullmatch("[0-9]+", x) for x in parts):
        return ""
    return "".join(words.get(x, x) for x in parts)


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


def boundary_stats(trials):
    # Group by the unpadded duration prediction, never the tensor width.
    result = {}
    for frames in (31, 32, 33):
        result[frames] = {}
        for mode in MODES:
            group = [r for r in trials.values() if r["frames"] == frames and r["mode"] == mode]
            stats = {"n": len(group), "prompts": len({r["text"] for r in group})}
            if group:
                stats.update(median=median(r["compute"] for r in group),
                             denoise_median=median(r["stages"]["denoise"] for r in group),
                             maximum=max(r["compute"] for r in group))
            result[frames][mode] = stats
    return result


def room_stats(trials):
    # Count identical PCM once, even if all three widths produced it.
    result = {}
    for reading in ("direct", "digits"):
        groups = {}
        for name, row in trials.items():
            if row.get("reading") == reading:
                key = (row["room"], row["pcm_sha256"])
                groups.setdefault(key, []).append(name)
        review = [names for (room, _), names in groups.items()
                  if any(trials[k][model+"_digits"] != room
                         for k in names for model in ("small", "medium.en"))]
        result[reading] = dict(unique_clips=len(groups), both_match=len(groups)-len(review),
                               needs_review=review)
    return result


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
                elif any(r[key] != trials[f"base_{seed}-{i}"][key]
                         for key in ("frames", "tokens", "duration")):
                    raise ValueError("Unmatched trial dimensions")
                r.update(change(originals[i],clip))
                trials[name]=r
    if {p.stem for p in folder.glob("*.wav")} != set(trials):
        raise ValueError("Unexpected WAV set")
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
                for s in SEEDS for i in range(len(prompts)))
    return dict(summary=stats, matching_width_pairs=matches, width_pairs=len(prompts)*len(SEEDS),
                boundaries=boundary_stats(trials), rooms=room_stats(trials) if transcripts else None,
                trials=trials,release_eligible=False,
                reason="Synthetic Mac CPU trials only. Need human review and device playback.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--transcripts",type=Path)
    args=p.parse_args()
    print(json.dumps(report(args.folder,args.transcripts),indent=2,ensure_ascii=False))
