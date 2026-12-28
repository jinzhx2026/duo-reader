"""Draft classification for one Duo outer recording; not an acceptance gate."""
from pathlib import Path

import original_sample_table as original

NAME = "03-turn76.mp4"
PIXELS = [1398, 2034]
AVC = ("avc1", "avc3")


def inspect(path, decoded, clean_stop):
    """Read only. Stop status and decoded rows must be independently attested.

    No caller in the product, workflow or receipt verifier. A matching result
    says nothing about actual video content, posture, capture or provenance.
    """
    if clean_stop is not None and type(clean_stop) is not bool:
        raise ValueError("clean_stop must be an attested bool or None")
    path = Path(path)
    if path.name != NAME:
        return "member-not-allowed"
    try:
        table = original.read(path)
    except (OSError, RuntimeError, UnicodeError):
        return ("original-unreadable" if clean_stop is True
                else "original-unreadable-stop-unconfirmed")
    if table["codec"] not in AVC or table["pixels"] != PIXELS:
        return "wrong-outer-stream"
    if len(set(table["compositionPTS"])) != table["count"]:
        return "duplicate-original-presentation"
    try:
        checked = original.verify(path, decoded, PIXELS, hevc=False)
    except (OSError, RuntimeError, UnicodeError) as exc:
        prefix = str(exc)
        if prefix == "native decode omitted original encoded samples":
            return "decoder-count-mismatch"
        if prefix in ("invalid decoded original PTS",
                      "native PTS cannot bind to original media clock"):
            return "decoder-clock-mismatch"
        if prefix in ("non-increasing native decoded PTS",
                      "native decoded timestamps differ from original composition table"):
            return "decoder-order-or-timestamp-mismatch"
        return "original-changed-or-unreadable"
    if any(checked[key] != table[key] for key in ("count", "timescale", "codec")):
        return "original-changed-or-unreadable"
    return "timing-match-only" if clean_stop is True else "capture-stop-unconfirmed"
