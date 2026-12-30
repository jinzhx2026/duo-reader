"""Dormant PTS admission for independently located PDF optical windows.
Never authenticates visual semantics, wall-clock alignment or App state.
The caller must verify each original movie digest against the recorder receipt
and fully decode it before passing the native decoder rows and window list.
"""
import math
import re

CLIPS = ("01-export", "02-import", "03-b-before-close", "04-a-ownership",
         "05-b-cold-original", "06-b-reflow-after")
# True means settled window; action windows have a separate minimum duration.
WINDOWS = (
    ("b-size20-reference", "02-import", True),
    ("b-26-before-fixed", "03-b-before-close", True),
    ("b-tap-fixed-to-original", "03-b-before-close", False),
    ("b-original-before-close", "03-b-before-close", True),
    ("a-22-preserved", "04-a-ownership", True),
    ("b-original-cold", "05-b-cold-original", True),
    ("b-origin-to-reflow", "06-b-reflow-after", False),
    ("b-26-after-cold", "06-b-reflow-after", True),
    ("a-original-final", "06-b-reflow-after", True),
)
MAX_GAP = 0.25

class Hold(ValueError):
    pass

def need(ok, reason):
    if not ok:
        raise Hold(reason)

def finite(value):
    return type(value) in (int, float) and abs(value) <= 86400 and math.isfinite(value)

def decode_rows(raw):
    need(isinstance(raw, str) and len(raw.encode("utf-8")) <= 4 << 20, "PTS_CAP")
    frames = {clip: [] for clip in CLIPS}
    done = set()
    for row in raw.splitlines():
        f = row.split()
        need(bool(f), "PTS_ROW")
        if f[0] == "DECODED":
            need(len(f) == 5 and f[1] in frames and f[1] not in done
                 and f[2].isascii() and f[2].isdecimal() and f[3] == "maxGap", "PTS_SUMMARY")
            clip = f[1]
            ts = frames[clip]
            need(len(ts) > 1 and int(f[2]) == len(ts), "PTS_COUNT")
            try:
                reported = float(f[4])
            except ValueError:
                raise Hold("PTS_SUMMARY")
            need(math.isfinite(reported) and math.isclose(reported,
                 max(b-a for a,b in zip(ts,ts[1:])), rel_tol=1e-7, abs_tol=1e-7), "PTS_SUMMARY")
            done.add(clip)
        else:
            need(len(f) == 3 and f[0] in frames and f[0] not in done
                 and f[1].isascii() and f[1].isdecimal(), "PTS_ROW")
            ts = frames[f[0]]
            try:
                t = float(f[2])
            except ValueError:
                raise Hold("PTS_ROW")
            need(math.isfinite(t) and int(f[1]) == len(ts) and
                 (not ts or t > ts[-1]), "PTS_ORDER")
            ts.append(t)
    need(done == set(CLIPS), "PTS_INCOMPLETE")
    return frames

def admit(raw_decoder_rows, windows, verified_movie_digests):
    """PTS only: no visual judgement or timestamp-to-wall inference."""
    frames = decode_rows(raw_decoder_rows)
    need(type(verified_movie_digests) is dict and set(verified_movie_digests) == set(CLIPS)
         and all(isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v)
                 for v in verified_movie_digests.values())
         and len(set(verified_movie_digests.values())) == len(CLIPS), "MOVIE_DIGESTS")
    need(type(windows) is list and len(windows) == len(WINDOWS), "WINDOW_COUNT")
    previous = {}
    for row, (name, clip, settled) in zip(windows, WINDOWS):
        need(type(row) is dict and set(row) == {"name", "clip", "start", "end", "sha256"}
             and row["name"] == name and row["clip"] == clip
             and row["sha256"] == verified_movie_digests[clip], "WINDOW_BIND")
        start, end = row["start"], row["end"]
        need(finite(start) and finite(end) and end-start >= (1.0 if settled else 0.4), "WINDOW_DURATION")
        ts = frames[clip]
        need(ts[0] <= start < end <= ts[-1] and start >= previous.get(clip, ts[0]), "WINDOW_ORDER")
        visible = [t for t in ts if start <= t <= end]
        need(len(visible) >= (5 if settled else 3), "WINDOW_FRAMES")
        need(max([visible[0]-start, end-visible[-1]] +
                 [b-a for a,b in zip(visible,visible[1:])]) <= MAX_GAP + 1e-9, "WINDOW_GAP")
        previous[clip] = end
    return "PDF_OPTICAL_PTS_WINDOW_GATE_ONLY_OK"
