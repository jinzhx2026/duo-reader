# Dormant exact-parent EPUB AX workflow builder

No native workflow is enabled by this directory. Use the clean repository
root, the actual full parent commit, and a private temporary output directory.
For next native activation, **require `--strict-original`**:

    python3 -B ci/epub-ax-workflow-draft/build_wiring.py --parent "$(git rev-parse HEAD)" --out /tmp/epub-ax-wired --strict-original --handoff
    python3 -B ci/epub-ax-workflow-draft/test_wiring.py --parent "$(git rev-parse HEAD)" --wired /tmp/epub-ax-wired --strict-original --handoff

Use `--handoff` on both commands only when the trigger commit also changes
HANDOFF_TAKEOVER_273.md. The exact trigger commit can modify only the generated
runner and add the single new workflow, plus that optional handoff.
The no-strict variant exists only for isolated regression of the original
workflow contract. Do not activate it for new native acceptance.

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
51 hash-pinned regular inputs, 78 passed unit tests (28 D09, 15 EPUB,
13 format, 3 observer, 10 boot, 9 original gate); default diagnostic:
48 inputs, 69 tests. YAML/Bash, exact commit scope, unchanged seal,
strict success/failure/skip branch and unrelated-change rejection passed
in isolated local fixtures. PyYAML is needed only for the offline workflow
builder test. No Apple SDK compilation or native dispatch performed.

Never dispatch a diagnostic while another native job is active and never
interpret its timing-altered pass as proof that the prior accessibility
defect is fixed.
