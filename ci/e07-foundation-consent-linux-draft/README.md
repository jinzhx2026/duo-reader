# E07 Foundation consent and request-state fixture lane — dormant source prep

Scope: formal public DuoReader bf05f9a64aab3e7e01c6a386205dedfa06423e66, exact selected E07 helper 689f17c72ee522a244818a0990eae6cd2737d4b7. This package adds no product source or workflow and does not start any service. The preparer consumes public frozen text files and produces exactly three external files. Five original patch inputs (four actual helper changes, the fifth AtlasCard-only), final strict recipe, selected E07/audio composition and two original Swift fixtures are pinned by Git blob hashes. Every helper patch stage and its inverse are exact. There is no alternate implementation or JS/Python model of the request state.

Actual unchanged Swift fixtures:
- LocalInsightChecks.swift: isolated random UserDefaults test suite, legacy implicit-on not consent, explicit grant/revoke/new grant, old ticket ABA refusal without waiting for notification, late completion/abandon cannot clear a newer ticket, exact captured source bytes and evidence revisions, cancellation/background/unavailability, valid result, original prompt bounds. The fake response string is not a model invocation. The synthetic suite is cleaned up on normal exit; use only disposable isolated HOME.
- ObservedReadinessTests.swift: availability loss observed with the matching captured ticket clears stale pending/presentation; recovery alone does not restart work; delayed older observations cannot clear fresh work. Merely projecting unavailable temporarily does not invalidate without an observation; this does not prove continuous readiness monitoring or actual SwiftUI delivery.

The actual prior owner PDF lexical Linux lane is only a toolchain/environment reference: public jinzhx2026/duo-cloud-ci commit 0236fec0055b26f50ada55a395c1cdf33b0a2020, .github/workflows/duo-isolated-swift-pdf-lexical.yml blob 4f4152da65d5719b032d9396f4ca908fc2c5a20f, prior run 52444059113. It is not E07 execution evidence. No record57/Unicode9/DOCX14 rerun is required.

Source-only staging and test (do not provide an actual user document or private workspace):
~~~sh
python3 -B prepare.py <frozen-public-inputs> <exact-public-owner-workflow.yml> <fresh-external-output-dir>
python3 -B test_prepare.py <frozen-public-inputs> <exact-public-owner-workflow.yml>
~~~
The second command checks two exact positive stages and 15 refusals (changed inputs, owner reference, preexisting output, output inside source, active helper, symlinks). Both commands use no network or external executables. Only a qualified disposable location may receive outputs. No Swift execution is implied by any successful preparation.

## Future pure compile/run example — separately authorized environment only

Do not run, fetch an image, activate a workflow, or change account/quota based on this README. The historical public owner route pinned the following image and isolation. In a separately authorized environment where the exact image is already available, use two individually bounded commands below. Each launches a fresh isolated container; both must pass independently. Mount only the verified, fresh three-file stage, not the repository, user files or credentials. The image must remain pinned and pull disabled; no model download/inference, no signing, no API or network access.

~~~sh
image='docker.io/library/swift@sha256:dea1cda968f50709f8a40d68efc84248c2402a12ec03bf2b0ca76cbafc939a39'
timeout 175s docker run --rm -i --pull=never --network=none --read-only --cap-drop=ALL \
  --security-opt=no-new-privileges --user "$(id -u):$(id -g)" \
  --tmpfs /tmp:rw,exec,nosuid,nodev,mode=1777,size=512m \
  --mount "type=bind,src=$verified_stage,dst=/fixtures,readonly" --workdir /fixtures \
  -e HOME=/tmp -e XDG_CONFIG_HOME=/tmp -e XDG_DATA_HOME=/tmp -e CLANG_MODULE_CACHE_PATH=/tmp/module-cache \
  "$image" /bin/bash -se <<'SWIFT'
set -euo pipefail
umask 077
test "$(uname -m)" = x86_64
swiftc --version > /tmp/toolchain
grep -Eq 'Swift version 6\.4\.3([[:space:]]|$)' /tmp/toolchain
grep -Eq '^Target: x86_64-.*linux' /tmp/toolchain
timeout 120s swiftc -swift-version 5 -parse-as-library -module-cache-path /tmp/module-cache LocalInsightRequest.swift LocalInsightChecks.swift -o /tmp/consent-check
timeout 25s /tmp/consent-check > /tmp/fixture.log
test "$(cat /tmp/fixture.log)" = 'LOCAL_INSIGHT_REQUEST_CHECKS_OK'
printf 'E07_FOUNDATION_CONSENT_REQUEST result=PASS app=not-run\n'
SWIFT

timeout 175s docker run --rm -i --pull=never --network=none --read-only --cap-drop=ALL \
  --security-opt=no-new-privileges --user "$(id -u):$(id -g)" \
  --tmpfs /tmp:rw,exec,nosuid,nodev,mode=1777,size=512m \
  --mount "type=bind,src=$verified_stage,dst=/fixtures,readonly" --workdir /fixtures \
  -e HOME=/tmp -e XDG_CONFIG_HOME=/tmp -e XDG_DATA_HOME=/tmp -e CLANG_MODULE_CACHE_PATH=/tmp/module-cache \
  "$image" /bin/bash -se <<'SWIFT'
set -euo pipefail
umask 077
test "$(uname -m)" = x86_64
swiftc --version > /tmp/toolchain
grep -Eq 'Swift version 6\.4\.3([[:space:]]|$)' /tmp/toolchain
grep -Eq '^Target: x86_64-.*linux' /tmp/toolchain
timeout 120s swiftc -swift-version 5 -parse-as-library -module-cache-path /tmp/module-cache LocalInsightRequest.swift ObservedReadinessTests.swift -o /tmp/readiness-check
timeout 25s /tmp/readiness-check > /tmp/fixture.log
test "$(cat /tmp/fixture.log)" = 'E07_OBSERVED_READINESS_ONLY_OK'
printf 'E07_FOUNDATION_OBSERVED_READINESS result=PASS app=not-run\n'
SWIFT
~~~

Do not conflate this future exact pure Foundation check with iOS settings durability on a restart, SwiftUI event delivery and explicit comparison UI, real Apple Intelligence readiness/Chinese support, source-store verification, live model request/response or physical Duo testing. Local UserDefaults on Linux is not Apple platform persistence proof. Both fixtures must actually execute to claim two successful Foundation checks. Current state: exact source reconstruction independently verified; standalone preparation and refusal scripts unexecuted; no Swift/native/model execution.
