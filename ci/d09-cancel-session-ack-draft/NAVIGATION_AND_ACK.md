# D09 private checkpoint contract (not implemented)
Base: b5f70e06 bounded ACK XCTest postimage e42aa460da2eec48507ffbf58256816890469de1465f9c615179fc0b4f1bc7e0.
Only the externally supplied fresh canonical UUID is rebound; no event
logger, raw interpolation, observer, new tap, deadline or ACK-reader change.
The launch environment value is correlation, not authentication.

Independently capture only fixed event kinds per private request: owned
donor save/readback; baseline chooser appearance, target selection, and
real acceptance (either native immediate single-selection dismissal or
actual Open/Add/Done tap and dismissal, observed distinctly); cancel-1
fresh chooser appearance then cancel and dismissal without selection;
cancel-2 fresh chooser appearance, target selected with confirmation
visible, no confirm tap, then cancel and dismissal; settled no intervening
chooser/action/callback. Owner-bound chooser identity must be distinct per
attempt, correlated to actual delegate entry, not inferred from labels,
wait logs, callback count or final shelf state. Baseline must bind donor
bytes to the canonical catalog row, not basename alone.

Before each ACK the independently authenticated host must bind owned
device boot and app/test process start+bundle+container, exact session,
request/stage/nonce, actual ordered navigation/callback prefixes and owned
store snapshots. Capture before and after the observation window and
require stable catalog, archive bytes, preferences and visible/hidden
staging within that checkpoint. Compare checkpoints according to the
state contract, without equating empty pre-import with baseline.

Bracket navigation, callback, request and snapshot on a verified shared
monotonic timeline or measured bounded time-domain correlation; reject
unknown domains and never derive authorization from epoch or reset an
expired 75-second XCTest budget at host receipt. Atomically publish the
exclusive exact 36-byte nonce ACK before the conservative common
deadline, after fresh request/cancel checks. Missing/mismatched/late or
unverified facts get no ACK; if cancellation races publication, acceptance
is blocked rather than reclaiming anybody's published file. Terminal
complete capture, extra-event check, original recording and owned cleanup
are independently required after ACKs; never await terminal capture to
release the current checkpoint. Fixed public category only; keep process,
session, navigation and storage observations private.

Scope: exact mechanical rebase only. No Apple compile, App, capture,
delegate/host interface, replay, original review or native acceptance.
