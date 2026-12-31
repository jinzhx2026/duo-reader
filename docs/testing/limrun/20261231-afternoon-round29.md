# 2026-12-31 afternoon / Round 29 — system split, dock ownership and cloud-route research

Status only. Product baseline: codex/shelf-atlas-273, 45fd4c226b9b8432f76f8ebf02f32c0938e65bbb. No production code, test driver, workflow, permission or native result changed.

## System split: distinguish OS capability from app layout

Official Apple Tech Talk 111464 describes all apps participating in the system split experience. Apple's TN3192 guidance for SDK27 makes the legacy UIRequiresFullScreen behavior a discrete resize behavior, not a supported means of opting out of system split. Setting supportsMultipleScenes false only limits multiple scenes of this app; it does not prevent another app sharing the display. The actual scene bounds, sizeRestrictions and windowResizability are relevant to responsive layout. Do not reintroduce an old plist hack or claim we disabled system split.

The system's toolbarVerticalEdge is a read-only preferred-axis signal; it does not simply force a right-side rail. Inner portrait may use a horizontal bar; the left and right system split lanes can place the external rail on different sides. No orientation spoofing or geometry override establishes a valid native arrangement. Distinguish measured full display, actual active panel, and system window bounds.

Actual stock review verified 21/21 source and ownership checks:
- LibraryView has seven conditional native home DuoBarItem actions; the four categories appear through a menu, not four dedicated dock slots.
- Its NavigationStack is independent of the sibling reader presentation. ShelfView opens ReaderScreen through its own ZStack/HingeBookWindow path.
- ReaderScreen still exposes its custom bottom PaperTools; a full reader-native dock migration is not in the formal product.
- There is no demonstrated system-split prevention.

## Minimal native-dock migration contract

Plan only, not a product patch. Establish one stable reader-owned native-toolbar host per book-open session. Do not recreate the host when preferred toolbar edge changes. First compare a zero-action host, then add exactly one independent, real native return-to-shelf action. Preserve existing layout measurements within the host, reading record, current note draft, in-flight work, and ordinary-phone behavior. The actual historical action stays as the safe fallback until the native alternative is verified independently visible, hittable and safe; do not show simultaneous duplicate controls or strand the reader with no return action.

Acceptance on a legitimately qualified Apple toolchain:
1. Ordinary portrait/landscape and actual Duo closed 0, open 180, and half 90, with independently observed active panel and window bounds, stable reading controls and no text overlap.
2. Actual system split attempt only if the provider supports the OS gesture, with a second real system app (e.g. Calculator) as positive control. If the attempt is unsupported, mark system split as HOLD, not successfully prohibited.
3. In a truly narrow/compact pane, safely degrade to single-page reading or show an expand affordance, preserve the same anchor and avoid obstructing content. Never mistake a narrow test viewport for actual OS split.
4. On the native return action, exercise actual touch, a single ArchiveAudit/return event and reopen the same sentence. Verify no duplicate action, no reset of the book's session or unrelated state, ordinary fallback unchanged. Use original targeted phase recording and independent posture/geometry; no forced orientation or fabricated successful action.

This is source evidence plus a future native contract. Native interaction, OS split and complete dock remain HOLD.

## Independent cloud research: Macswarm

Official Dec30 macOS sandbox API and Dec27 download links were reviewed. Canonical offering is a one-time 60-minute free allowance without a card, stopping when exhausted. Dec28 terms describe prepaid usage/no arrears. Actual guest sign-in presents Google, GitHub and work-email magic-link options and terms acceptance. No login, new account, confirmed OAuth scope or permission grant was completed. Exact Xcode27.3/27.2, protected path, real Duo inventory, native original recordVideo and a verifiable two-minute cap are not established. A scope choice was presented to the user; until consent and actual free-account limits can be verified, no Pod is opened. Do not treat marketing or a sandbox API as simulated-device proof. Buildkite remains HOLD for potential billing/overage.

Standard public GitHub metadata follow-up is due at 23:56 CST. The known same-image group-writable ancestor remains unresolved; no new native allocation or paid activity occurred in this round. The main and independent CI repositories remain distinct; no change to toolchain safeguards.

## Next

Keep the native dock lane independent of physical atlas roll and file-format acceptance. Use real qualified cloud paths when possible and test non-27.3-dependent work on a legitimately qualified 27.2 host first. No new test results or implementation are implied by this status note.
