# Offline official missing-only Apple runtime provisioning candidate
The actual read-only primary observer 52150197828 reported exact Xcode/SDK,
27.3 runtime absent, and global Duo device type listed. This alone cannot
prove the eventual installed runtime's supportedDeviceTypes shape or Duo boot.
This candidate uses the observer's frozen read-only bytes, then one exact
Apple official xcodebuild command (540s maximum, known direct client reaped
up to 2s) only when this same job's honest complete inventory shows exact
absence and exact toolchain/type. Existing unavailable/wrong/conflicting
or incomplete inventories, failure or timeout never authorize a second
install. Re-enumerate exactly once on success. A provisioned exact runtime
with missing/conflicting/unknown device compatibility does not pass. No
device create/boot/lease/cleanup, app, physical acceptance or opaque receipt.
No raw subprocess output, artifact or credentials. An outer hard cap of
12 minutes (4 × 27s initial calls, 542s provision/reap, 27s re-inventory,
43s headroom) covers bounded direct work, excluding process-creation stalls
that only the job hard stop can contain. The job's disposable VM, not this
client, owns platform services and their cleanup. No unrelated signals.
Only offline synthetic tests and actual unsupported Linux CLI ran.

Repository comparison: old Duo runtime install helper permits both missing and
unavailable, needs stronger new guard, but the one official command + exact
540s cap match. Exact owned cleanup V2 is not substituted by a synthetic
ledger; its internal deadline is 280s but its disjoint command maxima sum
to 220s (shutdown60 + optional shutdownVerify40 + delete60 + final
inventory60), leaving only 20s under the proposed 240s protected reserve.
Any further owned pre-inventory must be charged to the active budget before
cleanup; strict admission and result semantics must be retained in an
eventual true-boot adapter. An explicitly verified real supported-device
shape plus separately reviewed owned adapter is required before composing boot;
do not consume the old 52130663317 hinge path or relabel this as readiness.
