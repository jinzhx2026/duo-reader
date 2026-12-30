# Exact actor isolation repair for mixed root gate

Actual compiler-only diagnostic run52720351286/job163164272180 on identical failed immutable source confirmed PIN/VERSION PASS, then precisely two ACTOR_INITIALIZER errors: BundledFixtureRootProcessGate.swift L89:C25 and L90:C26, both nested Slot initializer calls to the actual @MainActor Reader and Library reservation constructors. No fixture ran. The original failure run52719667781 also reached compiler failure only.

Generated gate input 0d152740d3c21d503d2ea9e54cbeb92023ea7451; add @MainActor on the nested Slot class (one unique anchor), exact inverse restores input; output 2eeae0a19c7ed4b9ed26adef4de76c0adb8d4d97. Slot is only accessed by the enclosing MainActor root gate; this annotation aligns initializer and its state with actual reservation API isolation. No other source or fixture changes. Actual compile/run of the unchanged 16-unit fixture still required; no App or native evidence.
