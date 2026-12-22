"""Read the simulator's single-track MP4 without rewriting it."""
import json
import os
import struct
from pathlib import Path


def boxes(data):
    i = 0
    while i + 8 <= len(data):
        n, tag = struct.unpack_from(">I4s", data, i)
        if n < 8 or i + n > len(data):
            raise ValueError("unsupported MP4 box")
        yield tag, data[i+8:i+n]
        i += n


def u(data, i):
    return struct.unpack_from(">I", data, i)[0]


def clock(data):
    if data[0] != 0:
        raise ValueError("unsupported header version")
    return u(data, 12), u(data, 16)


def inspect(movie, markers, ready, stop):
    with movie.open("rb") as source:
        while True:
            n, tag = struct.unpack(">I4s", source.read(8))
            if n < 8:
                raise ValueError("unsupported top-level box")
            if tag == b"moov":
                if n > 64000000:
                    raise ValueError("oversized metadata")
                moov = list(boxes(source.read(n-8)))
                break
            source.seek(n-8, 1)
    ms, mt = clock(dict(moov)[b"mvhd"])
    tracks = [dict(boxes(b)) for k, b in moov if k == b"trak"]
    if len(tracks) != 1:
        raise ValueError("expected single video track")
    track = tracks[0]
    media = dict(boxes(track[b"mdia"]))
    if media[b"hdlr"][8:12] != b"vide":
        raise ValueError("no video")
    scale, media_ticks = clock(media[b"mdhd"])
    table = dict(boxes(dict(boxes(media[b"minf"]))[b"stbl"]))
    count = u(table[b"stsz"], 8)
    if not 0 < count < 1000000:
        raise ValueError("sample count")
    def expand(name):
        raw = table[name]
        values = []
        for i in range(u(raw, 4)):
            repeat, value = struct.unpack_from(">Ii" if raw[0] == 1 or (name == b"ctts" and b"cslg" in table) else ">II", raw, 8+i*8)
            if len(values) + repeat > count:
                raise ValueError("bad sample table")
            values.extend([value]*repeat)
        if len(values) != count:
            raise ValueError("short sample table")
        return values
    duration = expand(b"stts")
    offsets = expand(b"ctts") if b"ctts" in table else [0]*count
    edit = None
    if b"edts" in track:
        raw = dict(boxes(track[b"edts"]))[b"elst"]
        if raw[0] or u(raw, 4) != 1:
            raise ValueError("complex edits")
        length, origin, rate = struct.unpack_from(">Iii", raw, 8)
        edit = [length/ms, origin, rate/65536]
        if origin or rate != 65536:
            raise ValueError("nonidentity edit")
    pts = []
    tick = 0
    for step, offset in zip(duration, offsets):
        pts.append((tick + offset)/scale)
        tick += step
    pts.sort()
    if pts[0] < 0 or pts[-1] > tick/scale or tick != media_ticks:
        raise ValueError("sample duration mismatch")
    gaps = sorted(((y-x,x) for x,y in zip(pts,pts[1:])), reverse=True)
    events = []
    for name, when in markers:
        elapsed = when-ready
        events.append(dict(name=name, seconds=elapsed, inside=pts[0]<=elapsed<=pts[-1],
                           nearest_s=min(abs(p-elapsed) for p in pts)))
    return dict(scale=scale, count=count, edit=edit, container_s=mt/ms, media_s=tick/scale,
                first_pts=pts[0], last_pts=pts[-1], last_decode_tick=tick-duration[-1],
                cslg_shift_ticks=u(table[b"cslg"],4) if b"cslg" in table else None,
                largest_gaps_s_start=gaps[:5], edit_minus_media_s=mt/ms-tick/scale, edit_end_minus_last_pts_s=mt/ms-pts[-1],
                recorder_ready_epoch=ready, stop_requested_epoch=stop, events=events,
                last_marker_in_pts=bool(events and events[-1]["inside"]),
                visual_coverage="unverified", clock="simulator wall vs host ready, approximate")


def report(movie, markers, ready, stop):
    try:
        result = inspect(movie, markers, ready, stop)
    except Exception as exc:
        result = dict(visual_coverage="unverified", error=str(exc), markers=markers)
    summary = json.dumps(result, sort_keys=True)
    movie.with_name("sample-coverage.json").write_text(summary+"\n")
    print("E06 media", summary, flush=True)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
            print("Sample timing (visual coverage unverified)\n\n    " + summary, file=out)
