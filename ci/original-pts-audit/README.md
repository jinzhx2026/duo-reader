# Original simulator video timestamp audit and capture retry policy

Local, read-only diagnostic. No media or private attachment is included here.
No capture has been remuxed, transcoded, retimed, cropped, overwritten, joined
or published. This is not an additional accepted native receipt.

## Observed reason to reject the recent long native capture

Run 51909669528's second original simctl HEVC video has 5361 original packets
and 5361 decoded frames; actual video is 1206×2622, time base 1/600 second.
4004 B, 1165 P, 192 I frames. DTS is strictly increasing. Packet PTS is not
monotonic in decode order (2670 adjacent non-increasing pairs); that alone
is normal for encoded B-frame reordering. The shorter 311-sample export
control demonstrates 155 packet PTS reversals but has 311 unique packet PTS
and no DTS regressions. The independent full diagnostic confirms 311 decoded
frames, all raw and best-effort values match, and no non-increasing frame PTS.

Actual decoded per-frame presentation timestamp `pts` gives nine equal
adjacent values, first at frame index 296 (18936 ticks, 31.56s); not one
negative step among the nine. `best_effort_timestamp` has two negative steps,
at 296 (−6040 ticks, −10.0667s) and 5359 (−30029 ticks, −50.0483s).
FFprobe 7.1.6 changes its inferred best-effort value to its frame DTS at the first
duplicate, with 5062/5361 inferred values differing from raw PTS. The
FFmpeg 7.1 source documents the fault-count heuristic that explains this. Thus "two backwards original frame PTS" is an inaccurate
description: **nine actual PTS duplicates and two best-effort backwards
steps** both reject this timing evidence. Never substitute best effort,
DTS, sorted PTS, frame index or generated ticks for original timestamps.

MP4 media sample table has 5361 stts and ctts entries. stts has trailing
deltas 24236 and 36073/36073 ticks (40.393s and 60.122s), and the terminal
composition offset becomes negative in FFmpeg packet presentation mapping.
The container's 421.223s movie duration, 383.382s original sample PTS span, and host
capture interval are different measurements. Variable frame rate/static
screens can legitimately have long gaps; table anomalies do not establish
the cause of duplicate timestamps, dropped display updates, or app rendering
latency. A first duplicate in active UI well before failure teardown prevents
blaming all anomalies solely on recorder stop or the long static tail.

The actual UI case did not pass independently (no `02-import result`; second
return to shelf was not complete), and the cloud script exits before its
AVFoundation decoder when XCTest fails. This file therefore gives no native
AVFoundation sample-output result. It is not legitimate to call the product
or the recording accepted because FFmpeg decoded every frame.

## Diagnostic tool

    python3 -B audit.py /authorized/local/original.mp4
    python3 -B -m unittest discover -v

The classifier outputs counts, relative integer timestamps, timestamp
differences and sample table metadata. The original file's byte count/hash
is checked before and after. No output media is generated. Its strict
diagnostic return rejects non-increasing raw decoded PTS, non-increasing
DTS, inferred-timestamp substitution, missing/invalid timestamps or
sample count mismatch. Positive diagnostic result is **not** a receipt
pass, does not establish any visual quality, and does not replace the
native AVFoundation or independent original media verification.

## Legitimate mitigation and next-run policy

1. Resolve the actual second-return UI failure first. Don't immediately
   rerun a failed functional test under a new codec and call it evidence-only.
   Keep the original pre-existing native tests, dimensions, runtime, product,
   exact app/donor bytes, receipt, raw capture and all UI assertions unchanged.
   Continue the existing queued native Duo separately.
2. If the full actual XCTest passes, but capture/strict native or independent
   decode fails, do at most **one complete fresh rerun** of that exact case
   in a fresh disposable simulator with the same pinned Xcode 27.3/iOS 27.3,
   original HEVC capture, and explicit mapped screen. Save every original
   receipt separately; never combine a successful screenshot/test or clip
   from different attempts. Only a single run whose actual UI, raw original
   recording and strict native and independent full decode all pass is eligible
   for the separate authenticated receipt/visual review. Do not retry a
   recorder around the already-completed action.
3. Keep one recorder, one simulator case, one native job at a time; complete
   compilation before capture and decode only after stopping. Ensure normal
   SIGINT and wait, fresh empty destination, no force overwrite; retain
   request/ready/release/end/stop and hash. Avoid a concurrent screenshot,
   media decoder, GPU-heavy test or simulator. These reduce potential recorder
   scheduling contention, not prove a fix. Existing HEVC/NV12 combination
   already has proven good complete TXT/DOCX captures.
4. On an explicit XCTest failure, optionally use a test-only failure/teardown
   signal to ask host to stop the existing recorder promptly and preserve all
   frames up through failure (normal SIGINT/wait). Retain a short diagnostic
   tail if possible; missing marker still uses bounded normal failure handling.
   Never stop before the valid final-success signal and never suppress
   functional errors or shorten required UI waits. This prevents recording
   minutes of irrelevant failed-case SpringBoard time, but cannot cure
   duplicates that occurred earlier in UI actions. Keep failure capture
   distinct; do not use this as full-pass evidence.
5. If one exact rerun still fails the original capture gate, a legitimate
   *separate* experiment is fresh native simctl H.264 instead of HEVC, with
   all other factors fixed; use exact original full LCD dimensions, same
   native actions, same transcript/receipt identity, full AVFoundation NV12
   decoder, sample count, original strictly increasing PTS and independent
   raw decode. Make codec explicit in the candidate's request event,
   validator and distinct run metadata; no loosening the HEVC proof
   validator and no post-capture codec conversion. Earlier H264 also
   produced a near-tail timestamp regression, so this is not guaranteed.
   Do not repeat identical attempts indefinitely; if both fail, investigate
   native host/encoder/runtime scheduling or candidate alternate supported
   direct capture with separately approved full-original contract.
6. An independently recorded XCTest native video is a different capture
   mechanism (used by the historical paired Duo route); if considered,
   require its precise case/device, original dimensions, recording start
   and actual decoded span, complete raw sample checks, and authenticated
   original attachment. Do not silently substitute it for a required simctl
   original or mix different runs. Additional side-by-side capture could
   increase GPU load and is not a pretext to weaken tests.

No remux, re-encode, recovered timestamp, interpolation, duplicated/deleted
frames, segmentation gaps, screenshot substitute, shortened action sequence
or reduced dimensions can satisfy the existing original evidence gate.

## Primary references

- Apple, [Become a Simulator expert](https://developer.apple.com/videos/play/wwdc2020/10647/):
  documents native simctl recordVideo, GPU-backed encoding and supported
  HEVC/H.264 recording options.
- Apple, [Composition offset atom](https://developer.apple.com/documentation/quicktime-file-format/composition_offset_atom):
  distinguishes decode and composition order and their timestamp offsets.
- Apple, [Time-to-sample atom](https://developer.apple.com/documentation/quicktime-file-format/time-to-sample_atom):
  decode-duration table is a media-time mapping, not a wall-clock record.

- FFmpeg 7.1, [decode.c (guess_correct_pts)](https://ffmpeg.org/doxygen/7.1/decode_8c_source.html):
  compares PTS and DTS fault counters to estimate a timestamp. This explains
  the large direct divergence after the first duplicate in this file.

Conclusions about exact host cause are provisional. Native AVFoundation
output on a successful later run remains mandatory.
