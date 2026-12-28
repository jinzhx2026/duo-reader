# Inert local package App compile diagnostic, not release build

Use source guard.py prepare in the exact disposable E02 candidate checkout
from 568b90b2d6da719e215a4ddd68103bb761a08443; its 92284ed9 patch changes SpreadReader.swift alone. Fetch only
the official ZIPFoundation pinned commit 02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0
with no tags, depth 1 and no credentials into a separate owned scratch
directory, then detach; verify tree c9636773a59ac51af7aa84f4ec18f050f716a56a.
The exact manifest has no remote package dependencies; its CZLib alternative
is a system library, not a second Swift package. No user files.

make_spec.py emits adjacent E02.scratch-local-spec.yml in that disposable
checkout, replaces exactly the package's remote URL and exactVersion with
the checked local directory path, never edits tracked project.yml. Generate
with the existing digest-pinned XcodeGen, using --spec E02.scratch-local-spec.yml.
Generate a control from stock project.yml in a separate disposable clone
without building/resolving its remote package. Convert both generated pbx
files to JSON with plutil; require identical per-target Sources and target/
scheme/build setting membership; candidate graph must have one
XCLocalSwiftPackageReference to the exact checkout, one ZIPFoundation
product attached to the App only, zero XCRemoteSwiftPackageReference,
and no changed generated App/Share Info.plist bytes. Fail before build if
the pinned XcodeGen cannot emit that exact graph or emits another package.

Then use existing selected Xcode 27.3 27C47, SDK/Metal proof and existing
bounded unsigned App-only build for generic iOS Simulator. Keep identical
ARCHS/settings and CODE_SIGNING_ALLOWED=NO. No standalone package resolution
command, no remote checkout, no fallback URLs. Xcode necessarily evaluates a
local package manifest/graph itself; no claim that Xcode does no network I/O.
Use existing verified no-egress process policy if mandatory, or stop before
build rather than assume flags are a firewall. Audit real App/Share Swift
file lists and linked executables thereafter. Do not install, sign, test UI,
upload, or claim normal remote-resolution equivalence. If guard or host
availability fails, typecheck-only is honest diagnostic, not equivalence.
