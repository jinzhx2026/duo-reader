# Strict picker → synthetic pending store bridge (dormant)

Source base 3cdac9807ef349d66e68bfef70daa6215d9adc20. Linux-only synthetic bridge; no actual UIKit, Files callback, provider ownership or live app. Reuses exact actual Swift descriptor-store source `PendingFixtureStore.swift` blob 953c8c590c119844386b3a09257f40c61e3d8d7a from 02e38761947853d3750f1637aa5b17a22dbe56fa (no edits). New candidate not compiled in this commit.

Actual future integration anchors (not changed): PersonalShelf.swift ad378abbd5e015fba5a144a9e52a29a7a9bcb516 L44–78 real delegate and existing one-shot completion; LibraryView.swift 73ee907b5a7f391022f3b0da3a3c312057e6f882 L481–516 selection/dismissal; CollectionStore.swift 523db497f38d35e92b6376ee8553f51204928efb legacy receive/drain. See FILES_PICKER_RECOVERY_INTEGRATION.review.md 50d14ca64650599abd42218d075e73489e0b77a7. D09ControllerOutcomeJournal.swift 8a2868bcc034ecd2180a1a7c283b09f4247352a2 is a test-only observation sequence, not authority for this production operation.

One MainActor reference owns a current synthetic request, exact weak controller object identity, one selected payload, and one staging handoff. Matching invalid callback consumes only its own presentation; wrong/stale controller or request does not retire current. Selected handoff survives dismissal; cancellation/dismissal without selection grants nothing. Staging consumes selection before capture and blocks synchronous reentry. Fixture creates private synthetic root and one exact synthetic source, invokes the real existing descriptor store for the selected bytes, verifies known ticket retention, original bytes and one staged leaf. Capture closure in the fixture is not actual source-file descriptor ownership proof and is not a production interface. Format checks synthetic extension only; actual iOS UTType selection, controller binding, captured immutable source, stage identity, D04 manifest and restart/recovery require separate real integration. No legacy route/type expansion.

Run on a trusted Linux Swift host with existing Foundation/Glibc only:

```sh
swiftc -swift-version 5 -parse-as-library \
  ci/d04-strict-admission-rejection-draft/PendingFixtureStore.swift \
  ci/d04-strict-admission-rejection-draft/StrictPickerFixtureBridge.swift \
  ci/d04-strict-admission-rejection-draft/StrictPickerFixtureBridgeChecks.swift -o check
./check
```

Expected sole terminal marker `D04 STRICT PICKER SYNTHETIC REAL STORE FIXTURE OK`. Controls cover stale and foreign requests, wrong/expired controller, duplicate callback/bind, invalid multi/wrong format, cancelled/dismissed presentations, actual stage through same synthetic store, exact bytes/one leaf, foreign selection, capture failure consumed/no replay, no automatic enqueue, no unexpected extra file. No App, catalog, parser, persisted receipt, migration, automatic retry, UI or native proof.
