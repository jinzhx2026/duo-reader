# Inert source and provenance inputs
This directory contains no workflow, build entry point, artifact upload, or capability to launch the App. It does not change the established signed workflow or its acceptance policy. Actual generated-target binding, packaging/link execution, native signing, install, and launch are **unverified**.

- Source data pins the protected formal and base trees, the 122-file pre/post maps, and two exact non-Python Swift postimages. The source receipt only materializes and rechecks those files in an owned disposable lease. It performs bounded, read-only local Git checks against an exact revision.
- App admission identifies only the expected main App role in an owned bundle. It checks stable Info/executable identity, exact identifiers, thin generic arm64 iOS Simulator load commands and a structural signature range. It does not verify the signature or producer.
- The codesign module describes canonical verification argv and checks static system-tool and App identities. It never executes codesign or issues a signature receipt.
- The OpenStep subset and typed relation are separately hash-pinned and namespace-isolated inside the measured capsule. Syntax or an expected role does not prove a generated target. The relation requires an already-authenticated complete execution trace; it cannot create one. MATCH, DIFF and UNBOUND do not authorize signing, entitlements, installation, or release.

The five executable components total 26,744 raw bytes. The isolated import-only test transport measures 27,506 bytes. Both are gated at 65,536 before the test. Source data and test drivers are not executed inside that capsule. Exact files and digests appear in SHA256SUMS.

## Offline checks
Run with Python 3 from this directory:
- python3 -B test_app_artifact_admission.py
- python3 -B test_codesign_admission.py
- python3 -B test_compose_static_review.py

The optional python3 -B test_source_receipt.py also needs DUO_RECEIPT_REPO set to an already-populated local checkout at the exact revision pinned in its test. It needs no network, Apple tool, or CI. SOURCE-RECEIPT-ONLY is not proof of generation or build.

Before any further workflow review, the independent verifier still needs same-job exact generated App target and compiler filelists, complete bounded executed packaging/link/sign evidence bound to the same owned App, and independent strict signature success for that exact artifact under reviewed process/ownership/deadline/egress controls. Missing evidence stays unbound. There is no DER check or acceptance exception.
