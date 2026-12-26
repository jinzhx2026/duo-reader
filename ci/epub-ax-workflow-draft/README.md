# Dormant exact-parent EPUB AX workflow builder

No native workflow is enabled by this directory. From the clean repository
root, use build_wiring.py with --parent <actual full commit> and --out a
private temporary directory; --handoff only when modifying HANDOFF.
The generator verifies exact product baseline, observer preimages, and
inputs; it emits the exact runner plus a new workflow outside the checkout.
Use test_wiring.py independently from a Linux environment with PyYAML to
validate exact scope/pins and rejection of extra changes. This generator and
test are not part of native unittest discovery. Original test and encrypted
HEVC acceptance remain unchanged. Never dispatch a diagnostic while another
native job is active, and never interpret its timing-altered pass as proof
that the prior accessibility defect is fixed.
