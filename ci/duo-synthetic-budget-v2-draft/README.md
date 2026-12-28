# Synthetic dialect: cumulative process budget primitive (inert)

This checkpoint contains portable POSIX source and local regression tests only.
It has no provider integration, workflow, executable entry point, Xcode invocation,
fixture transcript, product source, generated build artifact, or real path data.
Do not activate any workflow from this directory.

One `Budget` owns a monotonic origin, shared absolute work limit, and separate
direct-reap reserve. Child streams share one physical 1 MiB cumulative read budget
across all children under that same instance. Saturation holds rather than reading
even a sentinel byte beyond the cap. The separate cumulative identity-read ledger
reserves the full physical same-descriptor size before reading. Nonzero return,
cap/identity failure or interruption latches terminal; partial pipe contents are
not returned. Direct reap authority does not establish descendant termination,
physical tool execution by descriptor, or verified cleanup of a provider VM.

Offline: run `sha256sum -c SHA256SUMS` and
`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -q test_budgeted`. Eight tests cover
actual dual 784,000-byte child outputs across one budget, combined-stream bound,
exit-7 terminal/no next spawn, a separate identity-exhaustion test proving no
next read, one immutable shared epoch, direct SIGINT/reap, and no-follow identity.
The local subprocesses are synthetic Python only.

This is not a native run candidate. Remaining gates before any separate hosted
experiment: reviewed exact provider/branch/fixture binding; one sealed entry that
starts this budget before Git and scratch setup; enforced hard provider timeout;
actual canonical root-owned Apple xcodebuild/clang and physical Xcode 27.3 (27C47)
simulator SDK27.3 identity and no aliases not already approved; fixed terminal
egress only. Unknown transcript dialect must remain unbound, not App evidence.
