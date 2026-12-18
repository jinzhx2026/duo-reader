"""Measure local Qwen3-TTS PCM arrivals on a fixed public excerpt, never a user's book."""
import argparse
from array import array
from http.client import HTTPConnection
import json
from pathlib import Path
import sys
import time
import wave

from narrate import DIRECTION, RATE

SAMPLE = ("雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。"
          "林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。"
          "信封上是她自己的字。收信的地址却是一座早已停用的灯塔。")
REQUEST = dict(input=SAMPLE, voice="serena", language="Chinese", instructions=DIRECTION,
               stream=True, stream_format="audio", response_format="pcm")


def assess(arrivals, reserve):
    """arrivals: (elapsed seconds, PCM bytes in this delivery); no speaker or network simulation."""
    total = 0
    first = None
    start = None
    delay = 0.
    gaps = 0
    previous = 0.
    for t, count in arrivals:
        if count <= 0 or t < previous:
            raise ValueError("Invalid arrival")
        if first is None:
            first = t
        if start is not None:
            missing = t - (start + total / (2 * RATE) + delay)
            if missing > 0:
                gaps += 1
                delay += missing
        total += count
        if start is None and total / (2 * RATE) >= reserve:
            start = t
        previous = t
    if not total or total % 2:
        raise ValueError("Incomplete PCM")
    return dict(first_packet=first, buffer_ready=start if start is not None else previous,
                duration=total/(2*RATE), delivery_seconds=previous, gaps=gaps, stalled_seconds=delay)


def probe(port, output):
    connection = HTTPConnection("127.0.0.1", port, timeout=90)
    body = json.dumps(REQUEST, ensure_ascii=False).encode()
    events, pcm = [], bytearray()
    start = time.monotonic()
    try:
        connection.request("POST", "/v1/audio/speech", body, {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200 or not response.getheader("Content-Type", "").startswith(
                ("audio/pcm", "application/octet-stream")):
            raise ValueError("Expected a local raw 24 kHz mono signed little-endian PCM response")
        while part := response.read1(1920):
            events.append((time.monotonic() - start, len(part)))
            pcm.extend(part)
            if len(pcm) > RATE * 2 * 90 or events[-1][0] > 180:
                raise ValueError("Limit exceeded")
    finally:
        connection.close()
    if pcm.startswith((b"RIFF", b"ID3", b"OggS")):
        raise ValueError("Expected raw PCM")
    reports = {str(ms): assess(events, ms / 1000) for ms in (120, 250, 500, 1000, 2000)}
    values = array("h", pcm)
    if sys.byteorder != "little":
        values.byteswap()
    if max(map(abs, values)) < 512 or len(values) < RATE:
        raise ValueError("Empty or short reading")
    with wave.open(str(output.with_suffix(".wav")), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)
    output.with_suffix(".json").write_text(json.dumps(dict(request=REQUEST, events=events, reports=reports),
                                                       indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--port", type=int, default=8091)
    args = parser.parse_args()
    probe(args.port, args.output)
