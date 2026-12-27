# CoreDevice exact installed screenrecording leaf help — dormant, read-only
 
Historical authenticated 52044874856 / b405274151e4feedc1422c8e2b6cad46767952de / fb3c6522f9fcbc2ba2ea878451ca36682c76a3ec returned parent capture help for old attempted screen-record. Parent help listed screenrecording and screenshot; exact new candidate leaf spelling comes from that real installed help. No device creation, boot, recording, physical device, target selection or media proof occurred. The leaf's options are unobserved. No guessed flags, capture command, inventory, API or frame/cadence guarantee.
 
New distinct diagnostic kind coredevice-screenrecording-help-only-v1, scope installed-leaf-help-only. Exactly three possible bounded commands: xcodebuild -version, xcrun --sdk iphonesimulator --show-sdk-version (exact Xcode 27.3/27C47/27.3 SDK, Apple Silicon Darwin), and xcrun devicectl device capture screenrecording --help. No other native commands or retries. Exact historical bounded per-stream 1 MiB process reader and source pins reused. Native runtime inventory not queried in this help-only stage; not evidence of runtime availability. Historical outer clean environment and private directory/umask must be retained in a separately bound outer. No activation here.
 
Source verification and actual future native *help-only* run from clean native checkout under private umask:
 
    python3 -I -B ci/devicectl-screenrecording-help-draft/help.py source --repo "$PWD"
    python3 -I -B ci/devicectl-screenrecording-help-draft/help.py run --repo "$PWD" --out "$PWD/citation-proof"
 
The latter always exits 2 by design and retains at most checks.json/run.log/toolchain.txt. Raw help private only; even actual leaf usage yields only leaf-help-observed-review-required, not capability or recording support. Parent/subcommand listing, unknown usage presentation, nonzero or incomplete help all stay blocked/review-unproven. If help spelling/flags differ, inspect genuine authenticated help; no parsing flags into an invocation. No device cleanup needed because commands contain no device or lifecycle operation.
 
Use existing exact historical ci/d09/seal.py fail and age streaming receiver ci/receipt/verify.py kind d09; only one ciphertext, digest and actual ZIP/id/digest check, no public raw, preserve intentional failure. Independently authenticate run/commit before private extracted receipt check:
 
    python3 -I -B ci/devicectl-screenrecording-help-draft/help.py classify --authenticated-proof PRIVATE_PROOF --run RUN --commit COMMIT
 
Reject old kind, wrong command, malformed manifest, member hash, wrong run/commit or any product pass. Classifier reproduces exact observation, not actual capture. No keys or actual private proof used authoring this candidate.
 
Offline tests: HELP_TEST_AGE=/local/age HELP_TEST_AGE_KEYGEN=/local/age-keygen python3 -B ci/devicectl-screenrecording-help-draft/test_help.py -v. Synthetic generated age only; exact old fail receiver transport and new independent help receipt classification. No actual Mac/Swift/native/help query or workflow activation.
