# Inert no-upload outward formatter

Run `python3 -B test_outward.py -v`. Standard library only; no Apple tools,
native runner, network or credentials. The formatter returns a single fixed
ASCII line as bytes; it does not print, read files, write CI file channels,
or spawn anything. The test reads only the adjacent source for an AST audit.

Inputs must come directly from a trusted local worker after its local checks,
not from compiler output, a path, CLI flags, a receipt, or an untrusted
process. Exact status and integer elapsed within the proposed 3600-second
guard are allowlisted; output has minute granularity. A real distinct
wrapper must isolate child stdout/stderr and file-command env, verify there
are no artifact/cache/upload/API or other egress paths, and independently
earn approval. This package does not prove actual signing, time budgets,
provenance, recorder readiness, OS sandbox confinement, or a native pass.
