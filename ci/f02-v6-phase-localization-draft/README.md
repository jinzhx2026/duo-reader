# F02/F03 V6 first phase localization (source-only)
Actual V5 52123573723 / 9d40d07e8722abccd880f818fce5938413d93cad:
structural authenticated proof blocked legacy-test, ValueError, empty first actual PS
transition, zero checkpoints, strict process/device cleanup. The actual phase does
call Popen before its first Host.monitor(), but no actual XCTest started marker
or xcodebuild output was retained. Empty ownedRows is valid initial absent state.
The next exact action is Native.runner() during Host.inspect(); original
Lease.cmd raises ValueError on any nonzero get_app_container command, whereas
polling only catches FileNotFoundError/CalledProcessError. This is a plausible
asynchronous runner-admission gap, NOT proven. Confinement, bundle/plugin identity,
actual binary hash and other gates may instead fail. No retry, no exception
suppression, no changed timestamps, no new native query.
 
Install this adapter against the exact V5 module loader before native diagnostic
runs: call localize.install(repo,s,b,h,life) just after s.modules(repo).
The original lifecycle function is extracted from exact frozen bytes via AST;
only the existing terminal failure catch adds failureOrigin. The only observed
commands are the original two exact owned simulator get_app_container queries
for the known XCTest runner bundle. At most their last two records are retained:
real rc/time/timeout, raw stream sizes and SHA (no raw other paths), strictly
owned-shaped path where present, and standard structured error domain/code if
present. Unknown errors remain unknown. Function/line records contain no path,
message, traceback locals, or other system/process data. Popen-returned is not a
test-start claim. The observer restores original collector even on failure.
The authenticated receiver calls validate on each phase using its original
owned device UUID/root; failure-only evidence is not a result, cannot advance
old proof, and must never be published as raw data. Complete phases retain
original fields and original acceptance. Exact V5 runtime/Metal/boot/Files,
XCTest identity/checkpoint and strict cleanup remain unchanged.

Run: python3 -B test_localize.py /path/to/official/repo -q
