"""Fixed public trace labels; no process APIs."""
RED = ("waitid-live", "getpgid-owned", "term-ok", "waitid-owned-exit", "getpgid-esrch")
LIVE = ("waitid-live", "getpgid-owned", "term-ok", "waitid-live", "getpgid-owned", "kill-ok", "direct-reaped")

def replay(case, history, owned, receipt):
    if case == "term-ignore" and history == LIVE and owned is True:
        return "historical-deadline", "reaped", "unknown", False
    if case not in ("cancellation", "leader-exit") or history != RED or owned is not True:
        return "red", "unproved", "unknown", False
    return "red", "reaped" if receipt == "owned-bounded-reap" else "unproved", "unknown", True
