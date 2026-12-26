# Dormant exact-parent EPUB AX workflow builder

No native workflow is enabled by this directory. Use the clean repository
root, the actual full parent commit, and a private temporary output directory.
For next native activation, **require `--strict-original`**:

    python3 -B ci/epub-ax-workflow-draft/build_wiring.py --parent "$(git rev-parse HEAD)" --out /tmp/epub-ax-wired --strict-original --handoff
    python3 -B ci/epub-ax-workflow-draft/test_wiring.py --parent "$(git rev-parse HEAD)" --wired /tmp/epub-ax-wired --strict-original --handoff

Use `--handoff` on both commands only when the trigger commit also changes
HANDOFF_TAKEOVER_273.md. The exact trigger commit adds only the single new
workflow, plus that optional handoff. First persist this dormant directory,
including `return_ax_run.sh`, in a non-activation commit. The generator
emits only the workflow and verifies the committed dedicated runner equals
the exact reviewed transformation of the unchanged shared
`ci/epub-d09/run.sh`. Both are independently hash-pinned, with hashes
7383e1a2c507c572345486076eb0de9420d70457ed2296918fc906eeb1decef8
(dedicated) and
d9497e74290ebc9b9c1333a517860d7c74f29485f86437a4b044951692de519b
(shared). Never add the shared runner to the trigger commit; other dormant
routes retain its exact input hash. The no-strict variant exists only
for isolated regression of the original workflow contract. Do not
activate it for new native acceptance.

The generator refuses a shallow local source, verifies the exact reviewed
workflow template, product baseline, observer preimages, and regular pinned
inputs. It calculates parent distances to the original format-candidate
baseline and integrated product baseline. The generated one-commit trigger
must fetch both objects: choose depth 128 or 256 with the exact +2 margin
for trigger and baseline. Refuse distances requiring over 256 rather than
using an unbounded fetch. In generated INPUTS, before toolchain and native
work, verify both actual commit objects, ancestor relationships and the
exact expected distance at HEAD; a missing or truncated history fails closed.

The strict gate runs only if the existing native EPUB test and validation
succeeded. It independently checks original encoded sample-ledger and
decoder sequences for exact case
DuoReaderUITests/EPUBRootTests/testExportEPUBSpineAndReopen, fails the
native result on disagreement, and appends only to protected run.log.
Original native UI checks, prepared runner, sealer inputs, encrypted
artifact transfer and outcome propagation remain unchanged. No extra
public artifact or raw evidence. The pinned boot retry and generic gate
offline tests are included before toolchain.

Offline on parent 09a0c2ab24272979815741967b18c9240fb24da5: baseline parent
distances 66/35, depth 128 actual local shallow fetch and integrated check
passed. Actual old depth64 and deliberately insufficient depth failed.
Depth bounds 126/127/254/255 and invalid values checked. Strict mode:
51 hash-pinned regular inputs, 78 passed unit tests (before runner isolation) (28 D09, 15 EPUB,
13 format, 3 observer, 10 boot, 9 original gate); default diagnostic:
48 inputs, 69 tests. YAML/Bash, exact commit scope, unchanged seal,
strict success/failure/skip branch and unrelated-change rejection passed
in isolated local fixtures. PyYAML is needed only for the offline workflow
builder test. No Apple SDK compilation or native dispatch performed.

Never dispatch a diagnostic while another native job is active and never
interpret its timing-altered pass as proof that the prior accessibility
defect is fixed.

Runner isolation retest on latest actual parent 6307a6f8d22b24dc4fe1f5fec93c9da1a18d36d4,
with a local-only dormant fixture commit: 128 depth, 52 strict pins and
78 passed unit tests; exact activation adds only the new workflow. No shared
runner modification and no second generated output. The earlier default
variant has 49 pins after runner isolation. Both original and dedicated
runner digests are verified before toolchain.
