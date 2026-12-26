# Read-only host help adjunct (dormant)

Use only as a separately reviewed adjunct to a later independently needed
native task, not a new allocation or modification of current TXT. On the same
Darwin arm64 host after exact DEVELOPER_DIR selection and the private
citation-proof/run.log exists (directory 0700, log 0600, single link):

    help_rc=0
    python3 -I -B ci/duo-host-help-draft/host_help.py --log citation-proof/run.log 3>&- || help_rc=$?

If the host-help adjunct returns 2, only capability assistance is blocked;
this does not alter the formal product gate. Do not print private run.log or
run the commands separately as a retry. Existing ciphertext sealer retains
run.log. No new artifact type needed. 0 means only five successful help/version
commands; it does not validate CLI flag semantics, actual simulator identities,
recording support, PTS or product evidence.

Fixed command tuple: xcodebuild -version, xcrun --sdk iphonesimulator
--show-sdk-version, xcrun devicectl device capture screen-record --help,
xcrun devicectl device info displays --help, xcrun devicectl device info
 details --help. Each subprocess timeout is at most 10 seconds with monotonic
50-second shared deadline (excluding negligible Python setup/cleanup); stop
on any failure/timeout, no retries. No device UUID, device list, device
creation, boot, app, capture or simulator state changes. Capture raw stdout/
stderr in private temporary files; accept at most 256 KiB combined per completed command (post-command size check, not a hard temporary-file quota);
never echo to workflow console. Non-Darwin/wrong toolchain fails closed.

Private log marker: each line begins COREDEVICE_HOST_HELP_V1 followed by
JSON containing type=command, label, argv, returnCode, stdout, stderr; final
summary type=summary, kind=host-help-only, commandsAttempted, complete,
seconds, deviceTouched=false, recordingAttempted=false,
capabilityEvidence=false, productEvidence=false (and blocker class only if
incomplete). No source/device evidence claim. Retain original logs unchanged;
review exact actual help before proposing any separate later booted-device
schema discovery. No public raw output or private key access.

Run python3 -B -m unittest -v in directory for seven synthetic tests (no
native/remote calls). No workflow activated or source committed by author.
