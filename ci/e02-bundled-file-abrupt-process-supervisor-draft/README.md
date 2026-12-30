# Dormant abrupt-receipt Swift supervisor

This is a separate controller candidate, not an App change. The original four-case fixture and its 11 exact reversible edits from product freeze 18eeac58a35ece787802b6d7dfa715eb92661281 remain byte-identical. Actual CI run 52709414528/job 163127679520 passed source pin/prepare/Swift toolchain/fixture compile, then failed immediately with rc127 invoking Python in the immutable container; **no process test marker**. Do not report abrupt tests passed from that attempt or infer confirmed Python absence until separately observed. This replacement uses the already proven Swift compiler and no Python inside the container. Source is not yet Swift-compiled or executed.

## Bounded execution

Retain the exact original donor 40-pin source chain, ABRUPT_EDITS.review.json bc727d4be3aa460f49a96b0bb980c0571c11b856, prepare.py 021865e5e3b3880e8d4023c3b9361a174c6561d7, and original generated helper ed4ff1221598ba49946d2c7f9480d296e99e88b1 / fixture c8ac0aad368b4e70916cc744e2c7c1ba46358f26. Keep the same digest-pinned Linux Swift 6.4.3 x86_64 Docker image, no network, read-only mounts, no capabilities or privileges, uid-bound private bounded /tmp. Build the exact same seven-unit fixture under umask077 to /tmp/abrupt-fixture. Only after it succeeds, compile this new exact source from read-only mount:

```sh
timeout 60s swiftc -swift-version 5 -parse-as-library -module-cache-path /tmp/module-cache /fixture-tools/AbruptSupervisor.swift -o /tmp/abrupt-supervisor
# Apply inherited hard and soft resource ceilings after both compiles.
ulimit -c 0
ulimit -f 1024
test "$(ulimit -Sc)" = 0 && test "$(ulimit -Hc)" = 0
test "$(ulimit -Sf)" = 1024 && test "$(ulimit -Hf)" = 1024
timeout 120s /tmp/abrupt-supervisor
```

On Linux Bash default units this is 1 MiB per file, or stricter if POSIX blocks are selected. Require exact bounded shell scope; don't run supervisor if ceiling or compile fails. New controller budget includes both compiles (110s + 60s), supervisor hard cap 120s (eight direct probes up to 12s each plus a single timeout/reap failure up to 3s). Allocate adequate wrapper/setup/teardown headroom; no change to original fixture checkpoints. Optional separate fixed category for Python executable presence may diagnose rc127, but not a prerequisite and must not invoke the prior Python controller.

Supervisor uses POSIX spawn with exact binary path, no shell command, and a single direct child per action. It checks the actual spawn PID and exact encoded Linux wait status, not an output-reported PID alone. A monotonic 12s deadline plus at most three seconds to reap direct own child on timeout; no process groups, no guessed process IDs, and never treat a timeout as checkpoint success. No Foundation.Process, which could independently reap children. A timeout signal is only made to the directly spawned child after waitpid confirms it has not been reaped; if wait ownership fails, immediately fail, no signal retries. Status is never interpreted from marker alone. Outer disposable container is the containment boundary if a syscall itself fails or stalls.

Each fixture path is a fresh private /tmp/duo-record-file.* directory with fd-bound identity, lstat, mode0700, effective UID. Exact member enumeration from held directory and only record.json plus one canonical UUID temporary before rename; no extra member accepted. Each member opened with no-follow, ordinary file mode0600, owner, single link, bounded exact bytes, device/inode/size/mtime/ctime + visible/held agreement before and after reads. Snapshot before and after the independent reader must match; prepublication pending temp remains exact and unmodified until fixture disposal. Disposes only the exact validated fresh directory members after proof, never retries or republishes. Failure leaves disposable container filesystem for teardown, not a speculative recovery action. Child stdout/stderr are bounded anonymous private files; check only exact PID-bearing expected marker with zero stderr, never emit any raw values.

Expected fixed ordered five lines (same as approved Python controller):
```
ABRUPT_CASE=GRACEFUL RESULT=PASS DISTINCT_PROCESSES=YES MEMBERS_READONLY=YES
ABRUPT_CASE=PRE_RENAME RESULT=PASS DISTINCT_PROCESSES=YES MEMBERS_READONLY=YES
ABRUPT_CASE=POST_RENAME_PRE_DIRSYNC RESULT=PASS DISTINCT_PROCESSES=YES MEMBERS_READONLY=YES
ABRUPT_CASE=POST_DIRSYNC_PRE_READBACK RESULT=PASS DISTINCT_PROCESSES=YES MEMBERS_READONLY=YES
ABRUPT_RECEIPT_OK CASES=4 POWER_LOSS=NOT_TESTED APP=NOT_RUN
```

No host crash or power loss, no production recovery/cleanup, owner binding, app, UserDefaults, external writer CAS, simulator or optical evidence is established. Actual source and runtime must be tested on the immutable image.
