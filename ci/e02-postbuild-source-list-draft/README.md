# Dormant E02 exact post-build Swift source-list audit

Independent read-only adjunct, no changes to existing compiler, product, workflow,
signed P0, Apple results or prior generation evidence. The old unsigned App + Share
audit checks SpreadReader membership, ShareViewController membership and a few
exclusions, **not** full exact App / Share source membership. Its actual Python
function accepts two synthetic counterexamples: minimal lists omitting 72 of 73
App inputs and the shared Inbox in Share, and duplicate App Inbox records.

New audit reads exactly one target-specific arm64 SwiftFileList per App / Share,
strict absolute record equality against already admitted exact prebuild source sets
(73 and 2, including shared Config/Inbox.swift). It rejects extra, duplicate,
missing, alias, alternate architecture, and UI-test list inputs. Bounded nofollow
file access, no path unquoting or normalization of compiler records. If native
Xcode 27.3 yields an additional generated Swift source or different list path,
fail closed and obtain separately reviewed evidence; do not infer a whitelist.
Invocation after same-host compile:
```python
wanted = prebuild.source(variant, True)
report = postbuild.verify(variant, derived, wanted)
```
Callers independently preserve same-host paired graph/prebuild verification and
recheck exact full source bytes and original product/arm64 lipo gates. This audit
does not prove invocation counts, actual Apple compile, Metal source command
or binary architecture. Existing separate Paper.metal source phase and Metal
probe are insufficient to prove actual App Metal inputs. Same-build Metal
compiler command and artifact mapping remain unverified; don't invent output forms.

Synthetic tests read the frozen public Git sources at HEAD
20bddffb0c16ac467b024e99afc4627a7adc2e8c, SHA256 verify each before dynamic
loading, then enumerate the actual prebuild.BASE Git tree and validate exact
pinned path-count/digest sets. No hand-maintained source list. Run in private
scratch with no native build:
```
python3 -B ci/e02-postbuild-source-list-draft/test_postbuild.py /path/to/public-repo -v
```
The 12 tests include actual old-audit counterexamples, exact positive,
missing shared source, extra, duplicate, cross-target, dotdot, two symlink
cases, wrong architecture, multiple lists and UI-test list rejection.
No activation, upload, signing or App/native result.
