# Group39-B V3 physical scratch and private early diagnostics — dormant

Actual failed V2 run52047958112/job160931937060 activation
1330d05dc4cbc3d63e81a86f839b38b64736ebd6 /
928c52c181cf0e163036487a1fdc38f0cc992df9, workflow SHA
15e916ea77598f3a9d9c9dffdd61a5c1c271867d57776f86ecee0f12eff6cc86.
Actual public INPUTS FAIL, no source-stage completion, no artifact; no
evidenced actual host or App compile. Preserve this failure; do not claim
a single proven actual root cause. Existing Group39-B product map
8d5e82f8e8d502c9fc6a303e1135139400726e8dce8e87e08975e608794e48e2 untouched.

## Specific reproducible cross-platform preflight defect

Frozen grouped runner test constructs root=Path(t)/"repo" from a Python
TemporaryDirectory, then later calls E04 loader in-process with unchanged
lexical path. E04 demands file.resolve()==file; closure regression likewise
demands p.resolve()==p. A symlink component in TMPDIR (macOS commonly
/var → /private/var) rejects this otherwise valid path. The subprocess-based
earlier check/prepare see physical Path.cwd, so may both pass.

Local exact frozen group test Tests.test_exact_39_and_actual_strict_proxy
under deliberately aliased TMPDIR reproduced actual check/prepare pass then
in-process E04 source failure at original test line25 / E04 module line39:
RuntimeError: exact module ci/combined36-purge-filelist-draft/run.py,
RC1 / 60.626s. Same exact test with physical TMPDIR passed RC0 /157.636s.
This proves a deterministic trigger, not the Mac's actual unseen path.
Physical scratch correction retains all original content/mode/path gates
and all original tests unchanged.

## V3

Generator binds actual failed V2 activation/tree/workflow and exact V2
generator freeze1681d9a7f96f2140b8087506990a01962f809b47 /
7e715d25ae60f943b692efad0fc02ee70b225624. Reproduces original actual V2
workflow bytes from its exact historical parent before rendering new path
on current parent. Old169 source pins plus actual V2 outer and exact prior
generator (=171); existing 11 package/ancestry/formal gates and parent+single
new path/mode/message/byte verification unchanged, extra prior generator
package and V2 activation tree checked, shallow512 cap retained.

Before any frozen source suite, create unique mode0700 scratch; canonicalize
via cd "$temp" && pwd -P and export this physical TMPDIR. All other source
regression/prepare commands and exact markers unchanged, no path validation
waived. Same verified age1.3.1 archive SHA and executable version validation
now occur before fetch and source-stage journal. Encryption failure prior
to trustworthy age means hard-red, no artifact, no raw fallback. Generic
public stage BEGIN/OK/FAIL only: FETCH, ANCESTRY, PINS, PACKAGE_TREES,
GROUP_REGRESSIONS, CLOSURE_REGRESSIONS, SOURCE_CHECK, PREPARE; age verification
also has stage markers. Private log redirection; bounded early failure
diagnostics use fixed six allowlisted files, each head+tail max2MiB, explicit
missing entries, strict regular single-link file/identity checks, fixed
schema/phase/exit/line/exact run and commit. No environment dump or generic
file collection. Only age recipient encryption and ciphertext SHA; raw
never uploaded, private scratch removed on shell EXIT. Failed early
encryption remains hard-red. Successfully sealed early failure emits
COMBINED39_B_V3_EARLY_INPUT_DIAGNOSTICS + phase/status and same
ENCRYPTED_COMPILE_DIAGNOSTICS ciphertext hash; transfer artifact only
diagnostics.age, separate name; final existing outcome step fails via
failure sentinel. A journal never counts as source or compile pass.
Private receiver must authenticate age and verify schema/run/commit/stage
before interpreting the bounded early log; it is not a compiler log or success.
Entire old four-host actual compiler command and strict positive gates,
compiler diagnostic plaintext/encryption and outcome block unchanged
except distinct V3 path/names/marker. Actual old15 not re-executed. No UI.

Unique future activation:
    .github/workflows/duo-combined39-d01-e01-e04-e05-host-closure-v3.yml
    Compile exact combined 39 D01 E01 E04 E05 with physical scratch and early diagnostics V3 [duo-combined39-d01-e01-e04-e05-host-closure-v3]

Generate only from latest root-approved parent, independent free xcode-27
150m, no workflow dispatch. Verify exact direct single child:
    python3 -B ci/combined39-b-early-diagnostics-v3-draft/generate.py --parent "$parent" --out "$fresh_out"
    python3 -B ci/combined39-b-early-diagnostics-v3-draft/generate.py --parent "$parent" --verify-head "$child"
Offline:
    python3 -B ci/combined39-b-early-diagnostics-v3-draft/test_generate.py . "$parent" -v

Actual local result 2/2 PASS12.972s: exact root parent
4eed5bdb67f447523c55947261c0bfe6d89e33f0 preview SHA
31741faaf3dc7b27b8e5a4dbc21d3c24e81b15a8c9fdd69e3994e7e2860d10b5,
171 pins/oldest child307. Bash syntax, exact direct child scope/trigger,
entire preexisting actual compile/gates/transfer/outcome block byte-identical
apart from explicit V3 names. Five synthetic Bash failure cases using a
mock encryptor, physical scratch from symlink runner temp, private capture
not printed, verified-ready success sealed hard-red, failure/no verified
encryptor hard-red and no ciphertext. Mock is not real encryption.
No native Mac, actual source host/Swift, workflow activation, push, formal
product or prior frozen source modification.
