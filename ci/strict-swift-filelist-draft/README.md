# Dormant exact SwiftFileList record membership candidate

No existing source, workflow, compiler, or actual historical result
modified. Exact inherited compiler source
ci/modular-compile-final-audit-draft/compile.py SHA256
0ca5962c08a5179b30d898399dd7e68ac59c4d9144470b3550f0cd8e373a687f
currently tests each expected resolved absolute path as a substring
anywhere in one target's SwiftFileList. Exact actual previous compiler
runs passed that historical predicate; raw native list bytes were not
retained or independently verified. They remain historical passes under
their original checks, not retroactive failures or evidence of new gate.

A concrete synthetic counterexample extracts and executes the actual
old Python AST predicate, with each required path appearing only as a
different record (suffix .disabled, prefixed unrelated path, embedded
text or literal quotes). The old predicate accepts all. New membership
requires full path record, not substring or union across target lists.
Actual wrong Xcode input has NOT been observed.

Primary upstream behavior: Swift frontend
https://github.com/swiftlang/swift/blob/main/lib/Frontend/ArgsToFrontendInputsConverter.cpp
(forAllFilesInFilelist and readInputFilesFromFilelist) passes LLVM
line_iterator records directly as input file paths.
https://github.com/swiftlang/llvm-project/blob/main/llvm/lib/Support/LineIterator.cpp
recognizes LF or CRLF without shell unquoting. This grounds narrow
plain-path parsing, not a claim about unobserved Xcode27.3 bytes.
The exact previous succeeded target predicate also expects resolved
absolute paths; new parser preserves that expectation. No quote
stripping, whitespace trimming, shell splitting, broad symlink
normalization or relative path inference. Blank lines allowed,
spaces within an actual absolute path preserved, NUL/bare CR or
non-absolute records rejected. If actual future native form differs,
private diagnostic and fail closed rather than guessing semantics.

Bounded regular single-link non-symlink file reads (2 MiB per list,
up to 64 per target), identical before/after file metadata, exact
per-target required paths in one list. Other complete absolute rows
allowed; formal source scope remains independently strict. Safe private
marker contains only target names, required counts and matching list
SHA256; rejection includes only class and matched/expected counts,
never file content, actual paths or raw public logs.

Future strict app successor can import filelist.py then call
filelist.install(first) before prior.strict_app(...). This process-local
wrap preserves the actual earlier compiler and strict generated-plist
audit plus binary checks; rechecks exact prepared source before
generation, runs actual old compiler exactly once, and then requires
new record membership. Existing old compiler marker may already
appear on a later new-gate failure, never promote it. Require both
new STRICT_SWIFT_FILELIST_EXACT_RECORDS OK and actual strict_app success
(and final independent aggregate marker) in a separately reviewed
future wrapper/workflow. No modification of frozen gate or activation.
First real Mac check remains pending, unknown forms fail closed.
No new runtime/UI launch or product/native claim.

    python3 -I -B ci/strict-swift-filelist-draft/test_filelist.py <repo-root> -q

5/5 offline tests PASS: actual old predicate counterexample,
plain LF/CRLF with spaces, strict target separation/no union,
symlink/NUL/bare CR negative, process-local old compiler boundary and
new failure propagation. Synthetic filelists and mocked compiler
boundary only, no actual Xcode or Swift.
