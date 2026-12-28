"""Pure outward formatter for a trusted worker; never runs a worker."""
_PREFIX = b"DUO_P0_SIGNED_LOCAL_ONLY"
_BLOCK = _PREFIX + b" blocked unmeasured\n"
_BUCKETS = tuple(str(i).encode("ascii") + b"m\n" for i in range(61))

def report(stage, elapsed_seconds):
    if type(stage) is not str or len(stage) > 21:
        return _BLOCK
    if stage not in ("signed-build-complete", "blocked"):
        return _BLOCK
    if type(elapsed_seconds) is not int or not 0 <= elapsed_seconds <= 3600:
        return _BLOCK
    token = b"signed-build-complete" if stage == "signed-build-complete" else b"blocked"
    return _PREFIX + b" " + token + b" " + _BUCKETS[elapsed_seconds // 60]
