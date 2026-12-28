# Dormant shared speaker stop ownership follow-up

Not equivalent to prior terminal callback fix. Owner commit
6b688d62afe9a25b249b3af7ec0607ca6ea18248 explicitly preserves unconditional
speaker.stop. Current official source f549701c7f732165066da2941fc3d40ec8e8fa63
has LampSettings.sample initialized by LampVoice(sharing: reader) and calls
sample.stop on disappearance and profile change even if preview has no active
request. LampVoice.stop currently unconditionally queues a clear/stop of
the shared synthesizer's then-current utterance. If the new reading owner
has already submitted before the old owner's stop reaches the queue, that
stop clears the new current/reply; an old owner with no active request is
also capable of clearing another owner. This is a source-bounded conditional
interleaving, not an actual iOS reproduction or a claim that UI lifecycle
currently permits simultaneous playback. Existing entry/exit order and
native callback policies remain unchanged.

Apply only after the previously reviewed owner terminal patch, whose exact
formal postimage is bb116e6074ee6ca3bddb6b53118e094681f57915a319ec3900bbb369c0dd7d6e.
New postimage d6b629a685e3fdf3d3635192c801f6af842c05dfdd5c1e2b5e07beb328ee6a4e.
One file, exact reversible scratch patch. Capture active LampRequest before
synchronously invalidating it in LampVoice.stop. Speaker now records request
identity with current utterance and reply at submission; stop without an
active request does not enqueue a conflicting shared-speaker cleanup.
Otherwise clear/stop only if the same identity still owns current on the
serial queue. Genuine terminal consumption clears its associated request
before forwarding; stale/duplicate terminal handling remains untouched.
An already-enqueued stop for a previous same owner request cannot clear
a replacement request. Local stop still clears playing/highlight,
stops studio, cancels volume observation/releases media as before. This
does NOT fix or assert global AVAudioSession ownership between objects,
concurrent play admission/queue semantics, interruption or audible output.
No provider calls, generated audio, product changes, signed build or workflow.
Do not apply to combined36/passive instrumentation without independently
reconstructing and rebinding exact source anchors.

Run `python3 -B test_shared_stop.py /path/to/complete/public/repo -v`.
Tests use actual pinned source + owner patch, exact blob hashes and
apply/reverse, and a deliberately synthetic serial-queue control-flow
projection using opaque identity tokens. Tests are not Swift compilation,
Apple callback or native reachability proof. Future separate actual
same-install UI scenario must prove old preview stopped, reader resumed with
new request, late old stop or terminal classified without false callback,
and explicit current pause still works; do not fabricate an OS callback.

Additional integration caution: currentRequest in this proposal tracks the
last submitted utterance; AVSpeechSynthesizer can queue utterances. If a prior
canceled utterance is still speaking when the next has been submitted, an ignored
old stop might allow prior audio to finish. The synthetic projection does not
model the actual speech queue or shared audio session. Before considering a
formal change, verify cancellation of the old utterance and that the newer one
actually starts and remains audible (not just current/reply identity). If
admission can overlap, a separately reviewed serialization policy may be
necessary. Do not deploy this dormant patch based on the model alone.
