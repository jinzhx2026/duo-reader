# E04 annotation/Atlas quiet and system Reduce Motion consistency

ROADMAP E04 is partial: gold emphasis and right-side editor exist, but the full selected-sentence → star → tree animation and reverse/undo sequence are not yet implemented. E03 fixed samples historically passed priority-only save/restart and E01/02 are separate. Do not relabel earlier functional evidence as animation acceptance.

Concrete source gap: service-desk desk.quiet preference ("减弱馆内动效") and OS accessibilityReduceMotion are already ORed in ReaderScreen, LibraryView, ReadingLamp etc. ReadingNote uses only OS state for its local 0.46s star toggle spring; Constellation uses only OS state for 24Hz decorative timeline, animated particle/phase/orbit. With quiet=true and OS=false these two still move despite app preference. On two exact source paths introduce a pure StudyMotionPolicy OR function, use it from both views, identity star transition in either reduced mode; existing no-spring branch and existing static timeline/zero phase/no moving edge dots now honor both. Normal mode unchanged. No new animation, path/graph generation, source quote, annotation persistence, save/cancel, actual reader selection, reduced OS flag mutation, or evidence claim. System/quiet independence preserved; no implicit disable of user interaction.

Exact actual combined36 52008882181 strict compile anchor 78e94919/tree6d0a2ebc, complete old map29ff3025; new two previously untouched product paths become 38 total map cfae3da1014bc53ec9998dc15e4388db6b9aa698c90ff78fd65899b883f79ddf. ReadingNote and Constellation above exact pre/post hashes in prepare.py. All old36 unchanged. Future A08 has a prior ReadingNote support pin, so if intentionally combining, do A08 on its exact old36 first/rebase ordered 38 successor explicitly; neither candidate's old pins are changed here.

From detached complete repo root:
    python -B ci/e04-reduced-motion-draft/test_source.py "$PWD" "$(git rev-parse HEAD)"
    python -I -B ci/combined36-purge-filelist-draft/run.py prepare --ref "$ACTIVATION"
    python -I -B ci/e04-reduced-motion-draft/prepare.py prepare --ref "$ACTIVATION"
    python -I -B ci/e04-reduced-motion-draft/prepare.py verify --ref "$ACTIVATION"
    python -I -B ci/e04-reduced-motion-draft/prepare.py extract-pure --ref "$ACTIVATION" --out /private/disjoint/e04-pure
    xcrun swiftc -o /private/disjoint/e04-pure/check /private/disjoint/e04-pure/Policy.swift /private/disjoint/e04-pure/StudyMotionChecks.swift
    /private/disjoint/e04-pure/check

Source-only suite reconstructs exact actual previous candidate, patch applies/reverses, all old36 unchanged, exact product scope and fixture, old source gap and actual source expression projected through four Boolean values, both actual view consumers, and drift/extra-path rejection. Actual pure Swift compiler/fixture and complete App/extension/XCTest compilation require Mac; no Swift tool available here. A future separate native route must actually enable desk quiet via normal service desk and observe selected original sentence priority add/remove and unchanged persisted source/graph; actual OS Reduce Motion must be independently changed and observed by real system controls, not injected. Independent original HEVC and optical review must verify static/reduced versus normal visual behavior. No native/actual animation/physical claim, no workflow or push.
