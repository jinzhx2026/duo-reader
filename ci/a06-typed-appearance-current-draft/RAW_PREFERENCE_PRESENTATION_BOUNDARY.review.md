# Raw preference presentation boundary (held, source review only)

Pinned public source: DuoReader/LampSettings.swift `07c6a8a544dc6f88f1c625424c53848a4f078c66`; ci/a06-owned-appearance-draft/owned-appearance.patch `3abd5b84c3b622d89ada9334ed896a7e0179b76c`; ci/a06-typed-appearance-current-draft/recipe.json `b2f3c89191f7ead07fa7d113d8ebf2bed13188b8`; README `4b9e24a775551493460578f03a9d0db1024a6056`.

The held renderer helper clamps points to 16...24 and finite dim to 0...0.36, with nonfinite dim mapped to 0. The common ReaderServiceDesk.pageSettings uses raw points for preview/label, raw dim for opacity and slider getter, and Int(((1-dim)*100).rounded()) for its label. Typed binding rebind alone does not normalize this presentation. These projected synthetic inputs are not evidence of actual corrupted preferences or a native crash.

| Raw points/dim | Held renderer points / brightness | Existing desk expression |
|---|---|---|
| 15 / NaN | 16 / 100% | raw 15; nonfinite Double to Int trap if evaluated |
| 25 / +infinity | 24 / 100% | raw 25; nonfinite Double to Int trap if evaluated |
| 20 / -0.1 | 20 / 100% | 110%, getter outside range |
| 20 / 0.5 | 20 / 64% | 50%, getter outside range |
| 20 / 0.18 | 20 / 82% | ordinary legal value, unchanged |

Future independent scope: share a pure, total normalized display projection between preview and desk points/dim/slider labels and control bounds. Explicit user edit/reset alone may write; a read of a fallback must not silently mutate stored settings or other book/layout/listening keys. Retain legal input behavior and distinguish any explicit recovery policy from display. No P0/entry, native, persistence, CI, or actual settings verification; no compilation or execution here. Formal source unchanged.
