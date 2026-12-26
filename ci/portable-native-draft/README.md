# Independent Mac fallback draft (not installed or triggered)

The existing `duo-cloud-ci` repository is public and separately scoped from the
DuoReader product. This directory is a dormant draft in the development branch,
not a provider config at its active path. Do not enable an account, change billing,
or grant OAuth to unrelated repos. Do not replace the existing CI main config.

## Provider gates

- [Codemagic exact image](https://docs.codemagic.io/specs-macos/xcode-27-3/)
  includes Xcode 27.3 27C47, iOS 27.3, iPhone 17 and iPhone Duo. Existing project
  previously actually ran Duo, but last recorded 243/250 free minutes was stale.
  [Personal free tier](https://docs.codemagic.io/billing/pricing/) currently gives
  250 minutes/month on M2. Confirm live balance at least the selected maximum
  and explicitly Pay-as-you-go OFF first. Do not add a payment method. The API
  trigger guard is consistent with historical existing CI branch usage; check
  allowed branch and current provider credentials before any trigger.
- [CircleCI exact image](https://circleci.com/docs/guides/execute/using-macos/)
  specifies Xcode 27.3 27C47; the provider image announcement
  [manifest link](https://discuss.circleci.com/t/xcode-27-3-released/55128)
  and [open-source free credits](https://circleci.com/docs/guides/plans-pricing/credits/)
  establish a candidate, not actual account availability. Free public macOS
  30,000 credits/month; verify current plan, rate, remaining credits, overage and
  auto-triggers before dispatch. If account authentication/authorization is needed,
  use only the already approved scope for the independent CI repo; never grant
  all repositories, add a card, switch plan, or follow default push triggers.
  Check with a short empty Duo probe first.
- Existing GitHub xcode-27 remains a working public free channel; keep independent
  jobs sequential and do not rerun the same case simultaneously on providers.
- [Historical identical capacity failures](https://github.com/actions/runner/issues/4833)
  and [GitHub community](https://github.com/orgs/community/discussions/211885)
  support retrying unassigned runs with backoff, not changing product or version.
  Offload Linux-safe checks, reserve actual simulator work for Mac. Intel/different
  Xcode and Xcode Cloud membership requirements prevent them being automatic
  free substitutes.

## Install only after free account and scope verification

Validate this shell and YAML before copying into a new dedicated branch
`ci-mac-27-3` of the approved CI repo. Copy `run.sh` as `portable/run.sh` and `limit.py` as `portable/limit.py`,
the appropriate provider template as `codemagic.yaml` or `.circleci/config.yml`.
Default CircleCI pipeline is inert (manual boolean false); Codemagic scripts guard
API/manual authorization and no PR. Do not create/enable automatic webhooks.
The provided public product SHA pins the exact integrated six-path product, a
separate fast-forward approval is needed before changing the tested commit. Any
unrelated provider plan, branch, config, or repo access is outside this draft.
Run one test case only, preferably probe for a previously unverified provider or
TXT/cancel for the existing verified one. The updated pin is 3f44cdab7687df2b8fbd72ca7e1e49435db05aca,
whose six-path product is unchanged; it contains the original TXT HEVC
capture option, not either unaccepted EPUB/return candidate. TXT uses that
option. DOCX host matrix path guard is adapted in the disposable checkout
only, after exact Xcode/SDK validation, with exact original and modified
SHA-256. No product paths change. DOCX uses the existing host matrix and
the actual Files test; its native 30-minute cap requires explicit free
balance check. EPUB baseline is diagnostic only (known reopen failure);
neither it nor dual PDF may duplicate an active GitHub job.

Native cases preserve existing actual UI recorder and all storage checks. No
product data, private key, raw video, logs, or credentials are published. Only
`portable-output/object.age` is an artifact; shell emits stage/outcome and
official provider build identity plus ciphertext hash. Provider logs/receipt
must bind exact job ID, run-number mapping, product SHA, artifact size, and
ciphertext SHA before private decryption. Codemagic maps the hex build ID's low
64 bits to the numeric receipt run field; confirm exact full ID in build log.
CircleCI uses its numeric build number. For a raw provider artifact, compute
its SHA against logged SEALED, then wrap the one object in a local ZIP to use
the existing verifier; local ZIP hash is not an independent provider archive
digest. Probe is purpose-specific encrypted JSON, not the D09 bundle or a
product/hinge recording verdict. Inspect it separately and verify actual
Duo model/runtime, two displays and cleanup.

Only static Bash syntax, config parsing, source gates (offline), and expected
input checks have been exercised for this draft. Actual provider access,
configuration, quota and deployment have not been verified in this run.

CircleCI driver runs under a 30-minute wall-clock cap (separate from its
no-output watchdog) to bound use and prevent one device from holding the job
indefinitely; budget at least the full cap plus setup before starting. A timeout
terminates the isolated process group and does not produce a valid native pass.
Codemagic workflow caps are 15/25/30 minutes and require enough free balance before
start. The free plan alone is not proof of account balance.
