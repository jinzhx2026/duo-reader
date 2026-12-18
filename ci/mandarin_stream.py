"""Serena B streaming adapter for a co-located vLLM-Omni server only.
The client must discard an unfinished passage on error. Never mark it read or cache it.
"""
from base64 import b64decode
from http.client import HTTPConnection
import json
from time import monotonic
from narrate import DIRECTION, RATE

MODEL = "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice"
MAX_LINE = 2 << 20


def request_for(passage):
    if passage.lang != "zh" or not passage.spoken.strip() or len(passage.spoken) > 100:
        raise ValueError("Expected one short Mandarin passage")
    return dict(model=MODEL, input=passage.spoken, voice="serena", language="Chinese",
                instructions=DIRECTION, stream=True, stream_format="sse", response_format="pcm")


def read_events(response):
    total = 0
    active = False
    # vLLM-Omni emits a single JSON data line per event.
    while line := response.readline(MAX_LINE+1):
        if len(line) > MAX_LINE:
            raise ValueError("Oversized speech event")
        if not line.startswith(b"data:"):
            continue
        event = json.loads(line[5:])
        if event.get("type") == "speech.audio.done":
            duration = event.get("duration")
            if not active or event.get("truncated") is not False:
                raise ValueError("Empty, truncated, or unverified speech")
            if not isinstance(duration, (int, float)) or not abs(duration - total / (RATE*2)) <= .025:
                raise ValueError("Incomplete stream duration")
            return
        if event.get("type") != "speech.audio.delta":
            raise ValueError("Unexpected speech event")
        if (event.get("response_format"), event.get("sample_rate"), event.get("channels")) != ("pcm", RATE, 1):
            raise ValueError("Unexpected audio format")
        chunk = b64decode(event["audio"], validate=True)
        total += len(chunk)
        if not chunk or len(chunk) % 2 or total > 90 * RATE * 2:
            raise ValueError("Invalid PCM length")
        if not active:
            active = any(abs(int.from_bytes(chunk[i:i+2], "little", signed=True)) >= 512
                         for i in range(0, len(chunk), 2))
        yield chunk
    raise ValueError("Missing terminal event")


def stream(passage, port=8091):
    """Closing the generator closes the request. Only full exhaustion confirms completion."""
    body = json.dumps(request_for(passage), ensure_ascii=False).encode()
    start = monotonic()
    connection = HTTPConnection("127.0.0.1", port, timeout=30)
    try:
        connection.request("POST", "/v1/audio/speech", body, {"Content-Type":"application/json"})
        response = connection.getresponse()
        if response.status != 200 or response.getheader("Content-Type", "").split(";")[0] != "text/event-stream":
            raise ValueError("Server did not accept the streaming request")
        for chunk in read_events(response):
            if monotonic()-start > 180:
                raise TimeoutError("Speech timed out")
            yield chunk
    finally:
        connection.close()
